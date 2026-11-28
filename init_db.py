#!/usr/bin/env python3
"""Inisialisasi database SQLite untuk lab Academics Nusantara.

Membuat tabel users, students, courses, grades, dan servers
lalu mengisinya dengan data dummy yang realistis.
"""
import hashlib
import os
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data", "academics.db")


def hash_password(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def init_db(db_path: str = DB_PATH) -> None:
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    if os.path.exists(db_path):
        os.remove(db_path)
    con = sqlite3.connect(db_path)
    cur = con.cursor()

    cur.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT
        );

        CREATE TABLE students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nim TEXT UNIQUE NOT NULL,
            full_name TEXT NOT NULL,
            major TEXT NOT NULL,
            semester INTEGER NOT NULL,
            email TEXT
        );

        CREATE TABLE courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            lecturer TEXT NOT NULL,
            sks INTEGER NOT NULL
        );

        CREATE TABLE grades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id),
            course_id INTEGER NOT NULL REFERENCES courses(id),
            score REAL NOT NULL
        );

        CREATE TABLE servers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            host TEXT NOT NULL,
            description TEXT
        );
        """
    )

    # ---------- users ----------
    users = [
        ("admin",     hash_password("admin123"),  "Administrator Sistem",  "admin",   "admin@akademinusantara.ac.id"),
        ("budi",      hash_password("dosen456"),  "Dr. Budi Santoso, M.Kom", "dosen", "budi.santoso@akademinusantara.ac.id"),
        ("sari",      hash_password("dosen789"),  "Dr. Sari Wulandari",    "dosen",   "sari.wulandari@akademinusantara.ac.id"),
        ("riko",      hash_password("mhs123"),    "Riko Pratama",          "mahasiswa", "riko.pratama@student.ac.id"),
        ("dewi",      hash_password("mhs456"),    "Dewi Lestari",          "mahasiswa", "dewi.lestari@student.ac.id"),
    ]
    cur.executemany(
        "INSERT INTO users (username, password_hash, full_name, role, email) VALUES (?,?,?,?,?)",
        users,
    )

    # ---------- students ----------
    students = [
        ("10122001", "Riko Pratama",       "Teknik Informatika",  4, "riko.pratama@student.ac.id"),
        ("10122002", "Dewi Lestari",       "Teknik Informatika",  4, "dewi.lestari@student.ac.id"),
        ("10122003", "Andi Saputra",       "Sistem Informasi",    4, "andi.saputra@student.ac.id"),
        ("10122004", "Maya Anggraini",     "Sistem Informasi",    2, "maya.anggraini@student.ac.id"),
        ("10122005", "Fajar Nugroho",      "Teknik Informatika",  2, "fajar.nugroho@student.ac.id"),
        ("10122006", "Lina Marlina",       "Manajemen",           6, "lina.marlina@student.ac.id"),
        ("10122007", "Bagus Wicaksono",    "Manajemen",           6, "bagus.wicaksono@student.ac.id"),
        ("10122008", "Putri Amelia",       "Akuntansi",           4, "putri.amelia@student.ac.id"),
        ("10122009", "Hendra Gunawan",     "Akuntansi",           8, "hendra.gunawan@student.ac.id"),
        ("10122010", "Nadia Rahmawati",    "Teknik Informatika",  8, "nadia.rahmawati@student.ac.id"),
    ]
    cur.executemany(
        "INSERT INTO students (nim, full_name, major, semester, email) VALUES (?,?,?,?,?)",
        students,
    )

    # ---------- courses ----------
    courses = [
        ("TIF2201", "Pemrograman Web",            "Dr. Budi Santoso, M.Kom",  3),
        ("TIF2202", "Keamanan Sistem Informasi",  "Dr. Sari Wulandari",       3),
        ("TIF2203", "Basis Data",                 "Dr. Hendra Wijaya",        3),
        ("SIK2201", "Analisis Proses Bisnis",     "Dr. Maya Kartika",         3),
        ("MNJ2201", "Manajemen Keuangan",         "Dr. Agus Salim",           3),
        ("AKU2201", "Akuntansi Keuangan Menengah","Dr. Ratna Dewi",           3),
    ]
    cur.executemany(
        "INSERT INTO courses (code, name, lecturer, sks) VALUES (?,?,?,?)",
        courses,
    )

    # ---------- grades ----------
    grade_rows = []
    for student_id in range(1, 11):
        # setiap mahasiswa mengambil 3 mata kuliah
        for course_id in [(student_id % 6) + 1, ((student_id + 2) % 6) + 1, ((student_id + 4) % 6) + 1]:
            score = 65 + ((student_id * 7 + course_id * 13) % 31)
            grade_rows.append((student_id, course_id, score))
    cur.executemany(
        "INSERT INTO grades (student_id, course_id, score) VALUES (?,?,?)",
        grade_rows,
    )

    # ---------- servers (untuk fitur monitor perpustakaan) ----------
    servers = [
        ("OPAC Perpustakaan Pusat",   "opac.perpus.akademi.local",  "Katalog online perpustakaan pusat"),
        ("Server Digital Library",    "dlib.akademi.local",         "Repositori e-book dan jurnal"),
        ("Server Sirkulasi",          "sirkulasi.akademi.local",    "Layanan peminjaman dan pengembalian"),
    ]
    cur.executemany(
        "INSERT INTO servers (name, host, description) VALUES (?,?,?)",
        servers,
    )

    con.commit()
    con.close()
    print(f"Database dibuat di {db_path}")
    print(f"  users: {len(users)}, students: {len(students)}, courses: {len(courses)}, grades: {len(grade_rows)}, servers: {len(servers)}")


if __name__ == "__main__":
    init_db()
