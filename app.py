#!/usr/bin/env python3
"""Academics Lab — aplikasi web akademik SENGAJA RENTAN command injection.

Aplikasi ini adalah LAB PEMBELAJARAN (mirip DVWA/bWAPP), dibangun di atas
template 'Academics' (Colorlib). Kerentanan command injection (CWE-78)
dimasukkan secara sengaja pada 3 fitur untuk latihan di lingkungan terkontrol.

JANGAN dijalankan di server produksi / jaringan publik.

Fitur rentan:
  1. /tools/diagnostik  — Diagnostik Jaringan (ping)  -> injection TERLIHAT (reflected)
  2. /laporan/ekspor    — Ekspor Laporan (nama arsip) -> injection TERLIHAT via nama file
  3. /tools/monitor     — Status Server Perpustakaan  -> injection BLIND (time-based)
"""
import hashlib
import os
import sqlite3
import subprocess
import time
from functools import wraps

from flask import (Flask, flash, redirect, render_template, request, session,
                   url_for)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "academics.db")
EXPORTS_DIR = os.path.join(BASE_DIR, "data", "exports")

app = Flask(__name__)
app.secret_key = "academics-lab-secret-key"  # lab saja, jangan dipakai produksi


# --------------------------------------------------------------------------
# Helper database & sesi
# --------------------------------------------------------------------------
def get_db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


# --------------------------------------------------------------------------
# Rute umum
# --------------------------------------------------------------------------
@app.route("/")
def index():
    if session.get("user"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        con = get_db()
        row = con.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        con.close()
        if row and row["password_hash"] == hash_password(password):
            session["user"] = {"id": row["id"], "username": row["username"],
                               "full_name": row["full_name"], "role": row["role"]}
            flash(f"Selamat datang, {row['full_name']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Username atau password salah.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    con = get_db()
    stats = {
        "students": con.execute("SELECT COUNT(*) c FROM students").fetchone()["c"],
        "courses": con.execute("SELECT COUNT(*) c FROM courses").fetchone()["c"],
        "grades": con.execute("SELECT COUNT(*) c FROM grades").fetchone()["c"],
        "users": con.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
    }
    students = con.execute("SELECT * FROM students ORDER BY nim LIMIT 5").fetchall()
    con.close()
    return render_template("dashboard.html", stats=stats, students=students)


@app.route("/mahasiswa")
@login_required
def mahasiswa():
    con = get_db()
    students = con.execute("SELECT * FROM students ORDER BY nim").fetchall()
    con.close()
    return render_template("mahasiswa.html", students=students)


@app.route("/nilai")
@login_required
def nilai():
    con = get_db()
    rows = con.execute(
        """SELECT g.id, s.nim, s.full_name, c.code, c.name, g.score
           FROM grades g
           JOIN students s ON s.id = g.student_id
           JOIN courses  c ON c.id = g.course_id
           ORDER BY s.nim, c.code"""
    ).fetchall()
    con.close()
    return render_template("nilai.html", rows=rows)


# ==========================================================================
# FITUR 1 — Diagnostik Jaringan (ping)
# KERENTANAN: input 'host' digabung langsung ke string perintah shell.
# Payload contoh: 127.0.0.1; id     atau     127.0.0.1 && cat /etc/passwd
# ==========================================================================
@app.route("/tools/diagnostik", methods=["GET", "POST"])
@login_required
def diagnostics():
    output = None
    host = ""
    if request.method == "POST":
        host = request.form.get("host", "").strip()
        if host:
            # VULNERABLE: shell menginterpretasi ; | & ` $( ) dari input user
            command = "ping -c 3 -W 2 " + host
            output = subprocess.getoutput(command)
    return render_template("diagnostics.html", output=output, host=host)


# ==========================================================================
# FITUR 2 — Ekspor Laporan Nilai (nama arsip dari user)
# KERENTANAN: parameter 'archive' dipakai langsung sebagai argumen shell zip.
# Payload contoh: laporan; id        atau        laporan $(whoami)
# ==========================================================================
@app.route("/laporan/ekspor", methods=["GET", "POST"])
@login_required
def export_laporan():
    output = None
    archive = ""
    if request.method == "POST":
        archive = request.form.get("archive", "").strip() or "laporan_nilai"
        # buat CSV sementara dari DB (bagian ini aman)
        con = get_db()
        rows = con.execute(
            """SELECT s.nim, s.full_name, c.code, c.name, g.score
               FROM grades g
               JOIN students s ON s.id = g.student_id
               JOIN courses c ON c.id = g.course_id
               ORDER BY s.nim, c.code"""
        ).fetchall()
        con.close()
        os.makedirs(EXPORTS_DIR, exist_ok=True)
        csv_path = os.path.join(EXPORTS_DIR, "laporan_nilai.csv")
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write("nim,nama,kode_mk,mata_kuliah,nilai\n")
            for r in rows:
                f.write(f"{r['nim']},{r['full_name']},{r['code']},{r['name']},{r['score']}\n")

        # VULNERABLE: 'archive' dari user langsung masuk ke perintah shell
        command = f"cd {EXPORTS_DIR} && zip -r {archive}.zip laporan_nilai.csv"
        output = subprocess.getoutput(command)
    return render_template("export.html", output=output, archive=archive)


# ==========================================================================
# FITUR 3 — Status Server Perpustakaan (blind command injection)
# KERENTANAN: output perintah dibuang, tapi perintah TETAP dieksekusi shell.
# Deteksi hanya lewat waktu respons (time-based): ; sleep 10
# ==========================================================================
@app.route("/tools/monitor", methods=["GET", "POST"])
@login_required
def monitor():
    servers = []
    result = None
    elapsed = None
    con = get_db()
    servers = con.execute("SELECT * FROM servers").fetchall()
    con.close()
    if request.method == "POST":
        host = request.form.get("host", "").strip()
        if host:
            # VULNERABLE: injection blind — tidak ada output, tapi shell jalan
            command = "ping -c 2 -W 1 " + host + " > /dev/null 2>&1"
            start = time.time()
            os.system(command)
            elapsed = round(time.time() - start, 1)
            result = (f"Pengecekan ke {host} selesai. "
                      f"Status layanan: dicatat oleh sistem.")
    return render_template("monitor.html", servers=servers, result=result,
                           elapsed=elapsed)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
