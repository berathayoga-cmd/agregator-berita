# ═══════════════════════════════════════════════════════════════════════════════
#  database.py  —  Operasi database SQLite (berita, bookmark, histori)
# ═══════════════════════════════════════════════════════════════════════════════

import sqlite3
import hashlib
from datetime import datetime
from contextlib import contextmanager
from config import DB_PATH


# ── Context manager koneksi ────────────────────────────────────────────────────
@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Inisialisasi semua tabel ───────────────────────────────────────────────────
def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS berita (
                id          TEXT PRIMARY KEY,
                judul       TEXT NOT NULL,
                url         TEXT NOT NULL UNIQUE,
                ringkasan   TEXT,
                sumber      TEXT NOT NULL,
                kategori    TEXT DEFAULT 'Umum',
                gambar_url  TEXT,
                waktu_pub   TEXT,
                waktu_ambil TEXT NOT NULL,
                dibaca      INTEGER DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS bookmark (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                berita_id   TEXT NOT NULL,
                waktu_simpan TEXT NOT NULL,
                FOREIGN KEY (berita_id) REFERENCES berita(id),
                UNIQUE(berita_id)
            );

            CREATE TABLE IF NOT EXISTS histori (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                berita_id   TEXT NOT NULL,
                waktu_baca  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scrape_log (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                sumber      TEXT NOT NULL,
                jumlah      INTEGER DEFAULT 0,
                status      TEXT DEFAULT 'ok',
                pesan       TEXT,
                waktu       TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_berita_sumber   ON berita(sumber);
            CREATE INDEX IF NOT EXISTS idx_berita_kategori ON berita(kategori);
            CREATE INDEX IF NOT EXISTS idx_berita_waktu    ON berita(waktu_pub DESC);
        """)


# ── Fungsi ID unik dari URL ────────────────────────────────────────────────────
def buat_id(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()[:16]


# ── Simpan list berita baru ────────────────────────────────────────────────────
def simpan_berita(list_berita: list) -> int:
    """Simpan berita ke DB, lewati yang sudah ada. Return jumlah baru."""
    baru = 0
    with get_conn() as conn:
        for b in list_berita:
            try:
                conn.execute("""
                    INSERT OR IGNORE INTO berita
                        (id, judul, url, ringkasan, sumber, kategori,
                         gambar_url, waktu_pub, waktu_ambil)
                    VALUES (?,?,?,?,?,?,?,?,?)
                """, (
                    buat_id(b["url"]),
                    b["judul"],
                    b["url"],
                    b.get("ringkasan", ""),
                    b["sumber"],
                    b.get("kategori", "Umum"),
                    b.get("gambar_url", ""),
                    b.get("waktu_pub", ""),
                    datetime.now().isoformat(),
                ))
                baru += conn.execute("SELECT changes()").fetchone()[0]
            except Exception:
                continue
    return baru


# ── Ambil berita dengan filter ─────────────────────────────────────────────────
def ambil_berita(
    sumber: list = None,
    kategori: str = None,
    kata_kunci: str = None,
    limit: int = 50,
    offset: int = 0,
) -> list:
    query = "SELECT * FROM berita WHERE 1=1"
    params = []

    if sumber:
        placeholders = ",".join("?" * len(sumber))
        query += f" AND sumber IN ({placeholders})"
        params.extend(sumber)

    if kategori and kategori != "Semua":
        query += " AND kategori = ?"
        params.append(kategori)

    if kata_kunci and kata_kunci.strip():
        kw = f"%{kata_kunci.strip()}%"
        query += " AND (judul LIKE ? OR ringkasan LIKE ?)"
        params.extend([kw, kw])

    query += " ORDER BY waktu_pub DESC, waktu_ambil DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(r) for r in rows]


# ── Hitung total berita (untuk paginasi) ──────────────────────────────────────
def hitung_berita(sumber: list = None, kategori: str = None, kata_kunci: str = None) -> int:
    query = "SELECT COUNT(*) FROM berita WHERE 1=1"
    params = []

    if sumber:
        placeholders = ",".join("?" * len(sumber))
        query += f" AND sumber IN ({placeholders})"
        params.extend(sumber)
    if kategori and kategori != "Semua":
        query += " AND kategori = ?"
        params.append(kategori)
    if kata_kunci and kata_kunci.strip():
        kw = f"%{kata_kunci.strip()}%"
        query += " AND (judul LIKE ? OR ringkasan LIKE ?)"
        params.extend([kw, kw])

    with get_conn() as conn:
        return conn.execute(query, params).fetchone()[0]


# ── Statistik per sumber ───────────────────────────────────────────────────────
def statistik_sumber() -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT sumber, COUNT(*) as jumlah,
                   MAX(waktu_ambil) as terakhir_diperbarui
            FROM berita
            GROUP BY sumber
            ORDER BY jumlah DESC
        """).fetchall()
    return [dict(r) for r in rows]


# ── Statistik per kategori ─────────────────────────────────────────────────────
def statistik_kategori() -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT kategori, COUNT(*) as jumlah
            FROM berita
            GROUP BY kategori
            ORDER BY jumlah DESC
        """).fetchall()
    return [dict(r) for r in rows]


# ── Berita terbaru (per jam) ───────────────────────────────────────────────────
def berita_per_jam() -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT strftime('%Y-%m-%d %H:00', waktu_ambil) as jam,
                   COUNT(*) as jumlah
            FROM berita
            WHERE waktu_ambil >= datetime('now', '-24 hours')
            GROUP BY jam
            ORDER BY jam ASC
        """).fetchall()
    return [dict(r) for r in rows]


# ── Bookmark ───────────────────────────────────────────────────────────────────
def tambah_bookmark(berita_id: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO bookmark (berita_id, waktu_simpan) VALUES (?, ?)",
            (berita_id, datetime.now().isoformat())
        )

def hapus_bookmark(berita_id: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM bookmark WHERE berita_id = ?", (berita_id,))

def cek_bookmark(berita_id: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM bookmark WHERE berita_id = ?", (berita_id,)
        ).fetchone()
    return row is not None

def ambil_bookmark() -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT b.* FROM berita b
            JOIN bookmark bm ON b.id = bm.berita_id
            ORDER BY bm.waktu_simpan DESC
        """).fetchall()
    return [dict(r) for r in rows]


# ── Histori baca ───────────────────────────────────────────────────────────────
def tambah_histori(berita_id: str):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO histori (berita_id, waktu_baca) VALUES (?, ?)",
            (berita_id, datetime.now().isoformat())
        )
        conn.execute(
            "UPDATE berita SET dibaca = dibaca + 1 WHERE id = ?",
            (berita_id,)
        )

def berita_terpopuler(limit: int = 5) -> list:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT * FROM berita ORDER BY dibaca DESC LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]


# ── Log scraping ───────────────────────────────────────────────────────────────
def log_scrape(sumber: str, jumlah: int, status: str = "ok", pesan: str = ""):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO scrape_log (sumber, jumlah, status, pesan, waktu) VALUES (?,?,?,?,?)",
            (sumber, jumlah, status, pesan, datetime.now().isoformat())
        )

def ambil_log_scrape(limit: int = 20) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM scrape_log ORDER BY waktu DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


# ── Hapus berita lama ──────────────────────────────────────────────────────────
def hapus_berita_lama(hari: int = 7):
    with get_conn() as conn:
        conn.execute(
            "DELETE FROM berita WHERE waktu_ambil < datetime('now', ? || ' days')",
            (f"-{hari}",)
        )
