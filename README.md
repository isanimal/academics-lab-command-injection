# Academics Lab — Lab Latihan Command Injection

Aplikasi web akademik **SENGAJA RENTAN** terhadap *command injection* (CWE-78),
untuk pembelajaran keamanan aplikasi web. Dibangun di atas template
**Academics** (Colorlib) dengan **Flask + SQLite**, dikemas dalam **Docker**.

> ⚠️ **Hanya untuk latihan di lingkungan terkontrol (lab lokal).**
> Jangan dijalankan di server produksi atau jaringan publik. Semua kerentanan
> dimasukkan secara disengaja, ditandai komentar `VULNERABLE` di source code.

---

## 1. Cara Menjalankan

### Dengan Docker (disarankan)

```bash
cd academics-lab
docker compose up --build
```

Buka browser: **http://localhost:5000**

### Tanpa Docker (lokal)

```bash
cd academics-lab
pip install -r requirements.txt
python init_db.py          # buat SQLite + data dummy
python app.py              # jalan di http://localhost:5000
```

### Akun login (tersedia di halaman login juga)

| Username | Password  | Role      |
|----------|-----------|-----------|
| `admin`  | `admin123`| Admin     |
| `budi`   | `dosen456`| Dosen     |
| `riko`   | `mhs123`  | Mahasiswa |

---

## 2. Fitur & Data

Database SQLite (`data/academics.db`, dibuat otomatis) berisi data dummy
yang realistis:

- **users** — 5 pengguna (admin, dosen, mahasiswa)
- **students** — 10 mahasiswa dengan NIM, prodi, semester
- **courses** — 6 mata kuliah beserta dosen pengampu
- **grades** — 30 entri nilai
- **servers** — 3 server perpustakaan (untuk fitur monitoring)

Halaman normal: Beranda (dashboard statistik), Data Mahasiswa, Nilai.
Halaman latihan: 3 fitur di bawah.

---

## 3. Tiga Fitur Command Injection

### Fitur 1 — Diagnostik Jaringan (`/tools/diagnostik`) — Reflected

Input IP/hostname digabung langsung ke perintah shell
`ping -c 3 -W 2 <host>`. **Output perintah tampil langsung di halaman.**

Payload latihan:

```
127.0.0.1; id
127.0.0.1 && cat /etc/passwd
127.0.0.1 | ls -la /
127.0.0.1 $(whoami)
```

### Fitur 2 — Ekspor Laporan Nilai (`/laporan/ekspor`) — via nama file

Nama arsip ZIP dari user dipakai langsung sebagai argumen shell
`zip -r <nama>.zip laporan_nilai.csv`.

Payload latihan:

```
laporan; id
laporan$(id)
laporan; ls -la data/exports
```

Perintah `zip` biasanya gagal (nama tidak valid), tapi perintah setelah `;`
atau di dalam `$()` tetap dieksekusi — hasilnya terlihat di kotak output.

### Fitur 3 — Status Server Perpustakaan (`/tools/monitor`) — Blind

Sama seperti fitur 1, tetapi **output perintah dibuang** (`> /dev/null`).
Kerentanan hanya bisa dikonfirmasi lewat **waktu respons (time-based)**:

```
opac.perpus.akademi.local; sleep 10   →  waktu proses +10 detik
opac.perpus.akademi.local; sleep 5    →  waktu proses +5 detik
```

Halaman menampilkan "Waktu proses: X detik" — bandingkan request normal
(~0–2 detik) dengan request ber-payload.

---

## 4. Struktur Proyek

```
academics-lab/
├── app.py               # Flask app (kerentanan ditandai komentar VULNERABLE)
├── init_db.py           # generator SQLite + data dummy
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── data/
│   └── academics.db     # dibuat otomatis oleh init_db.py / Dockerfile
├── templates/           # Jinja2 templates (tampilan template Academics)
└── static/              # css, js, fonts, images dari template asli
```

---

## 5. Di Mana Letak Kerentanan (untuk pembelajaran)

`app.py`:

| Fitur | Baris kode | Pola rentan |
|---|---|---|
| Diagnostik | `subprocess.getoutput("ping -c 3 -W 2 " + host)` | string concat → shell |
| Ekspor | `subprocess.getoutput(f"cd {EXPORTS_DIR} && zip -r {archive}.zip ...")` | f-string → shell |
| Monitor | `os.system("ping ... " + host + " > /dev/null 2>&1")` | string concat → shell, output dibuang |

Ketiganya lolos melewati shell, sehingga karakter `; | & $ ( )` dari input
dieksekusi sebagai perintah baru.

---

## 6. Cara Memperbaiki (Mitigasi)

1. **Terbaik: hindari shell.** Ganti dengan pustaka native — mis. ekspor ZIP
   dengan modul `zipfile`, ping dengan pustaka Python.
2. **Jika terpaksa: argument array tanpa shell.**

   ```python
   subprocess.run(["ping", "-c", "3", "-W", "2", host], check=False)
   ```

   Input dianggap **satu argumen**, `;` `|` `&` tidak diproses shell.
3. **Whitelist input.** Validasi format sebelum menyentuh perintah:

   ```python
   import re
   if not re.fullmatch(r"[A-Za-z0-9.-]+", host):
       abort(400)
   ```

   Untuk nama arsip: `re.fullmatch(r"[A-Za-z0-9_-]+", archive)`.
4. **Jangan andalkan escaping manual / blacklist** — mudah di-bypass
   (`$IFS`, base64, backtick vs `$()`).
5. **Hardening**: jalankan container non-root, tanpa `network host`,
   batasi resource (sudah dipasang di `docker-compose.yml`).

Setelah memperbaiki, uji ulang semua payload di atas — semuanya harus gagal.

---

## 7. Catatan Etika

Gunakan lab ini hanya pada lingkungan milik sendiri atau yang mendapat izin
eksplisit. Kerangka pembelajaran setara: DVWA, bWAPP, PortSwigger Web
Security Academy. Eksploitasi sistem tanpa izin adalah tindakan ilegal.
