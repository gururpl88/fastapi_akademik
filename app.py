# app.py
import os
import sqlite3
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

DB_NAME = os.getenv("DB_PATH", "akademik.db")

def get_db_connection():
    # check_same_thread=False aman karena koneksi dibuat per-request
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def ensure_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS siswa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nama    TEXT NOT NULL,
            nis     TEXT NOT NULL UNIQUE,
            jurusan TEXT NOT NULL
        );
    """)
    conn.commit()
    conn.close()

# buat DB & tabel kalau belum ada
ensure_db()

@app.get("/")
def home():
    return jsonify({"message": "API Python berjalan"})

@app.get("/healthz")
def healthz():
    return jsonify({"status": "ok"})

# ========================
# GET (Read All)
# ========================
@app.get("/api/siswa")
def get_siswa():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM siswa ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ========================
# POST (Create)
# ========================
@app.post("/api/siswa")
def tambah_siswa():
    data = request.get_json(silent=True) or {}
    nama = data.get("nama")
    nis = data.get("nis")
    jurusan = data.get("jurusan")

    if not nama or not nis or not jurusan:
        return jsonify({"error": "Field nama, nis, jurusan wajib diisi"}), 400

    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO siswa (nama, nis, jurusan) VALUES (?, ?, ?)",
            (nama, nis, jurusan),
        )
        conn.commit()
    except sqlite3.IntegrityError:
        # kemungkinan nis sudah ada (UNIQUE)
        conn.close()
        return jsonify({"error": "NIS sudah terdaftar"}), 409
    conn.close()
    return jsonify({"message": "Siswa berhasil ditambahkan"}), 201

# ========================
# PUT (Update partial/opsional)
# ========================
@app.put("/api/siswa/<int:id>")
def update_siswa(id: int):
    data = request.get_json(silent=True) or {}
    fields, params = [], []

    for col in ("nama", "nis", "jurusan"):
        if col in data and data[col] is not None:
            fields.append(f"{col}=?")
            params.append(data[col])

    if not fields:
        return jsonify({"error": "Tidak ada field yang diupdate"}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM siswa WHERE id=?", (id,))
    if cur.fetchone() is None:
        conn.close()
        return jsonify({"error": "Siswa tidak ditemukan"}), 404

    try:
        cur.execute(f"UPDATE siswa SET {', '.join(fields)} WHERE id=?", (*params, id))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "NIS sudah terdaftar"}), 409

    conn.close()
    return jsonify({"message": "Siswa berhasil diperbarui"})

# ========================
# DELETE (Delete)
# ========================
@app.delete("/api/siswa/<int:id>")
def delete_siswa(id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM siswa WHERE id=?", (id,))
    if cur.fetchone() is None:
        conn.close()
        return jsonify({"error": "Siswa tidak ditemukan"}), 404

    cur.execute("DELETE FROM siswa WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return jsonify({"message": "Siswa berhasil dihapus"})

# ========================
# Run lokal (Render pakai gunicorn)
# ========================
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
