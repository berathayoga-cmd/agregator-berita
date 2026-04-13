# ═══════════════════════════════════════════════════════════════════════════════
#  scraper.py  —  Engine pengambilan berita via RSS feed
# ═══════════════════════════════════════════════════════════════════════════════

import feedparser
import requests
import re
import time
from datetime import datetime
from bs4 import BeautifulSoup
from config import SUMBER, KATEGORI, MAX_BERITA_PER_SUMBER
from database import simpan_berita, log_scrape

# ── Header HTTP yang sopan ─────────────────────────────────────────────────────
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}


# ── Bersihkan HTML dari teks ───────────────────────────────────────────────────
def bersihkan_html(teks: str) -> str:
    if not teks:
        return ""
    teks = re.sub(r'<[^>]+>', ' ', teks)
    teks = re.sub(r'&[a-zA-Z]+;', ' ', teks)
    teks = re.sub(r'\s+', ' ', teks).strip()
    return teks[:500]


# ── Format waktu RSS ke string ISO ────────────────────────────────────────────
def format_waktu(entry) -> str:
    for attr in ("published_parsed", "updated_parsed"):
        t = getattr(entry, attr, None)
        if t:
            try:
                return datetime(*t[:6]).isoformat()
            except Exception:
                pass
    return datetime.now().isoformat()


# ── Ambil gambar dari entry RSS ────────────────────────────────────────────────
def ambil_gambar(entry) -> str:
    # Coba dari media_content
    media = getattr(entry, "media_content", [])
    if media and isinstance(media, list):
        url = media[0].get("url", "")
        if url:
            return url

    # Coba dari media_thumbnail
    thumb = getattr(entry, "media_thumbnail", [])
    if thumb and isinstance(thumb, list):
        url = thumb[0].get("url", "")
        if url:
            return url

    # Coba dari enclosures
    enc = getattr(entry, "enclosures", [])
    if enc:
        for e in enc:
            if "image" in e.get("type", ""):
                return e.get("href", "")

    # Coba ekstrak <img> dari summary
    summary = getattr(entry, "summary", "") or ""
    soup = BeautifulSoup(summary, "html.parser")
    img = soup.find("img")
    if img:
        return img.get("src", "")

    return ""


# ── Deteksi kategori dari judul & ringkasan ────────────────────────────────────
def deteksi_kategori(judul: str, ringkasan: str) -> str:
    teks = (judul + " " + ringkasan).lower()
    skor = {}
    for nama_kat, info in KATEGORI.items():
        if nama_kat == "Semua":
            continue
        cocok = sum(1 for kw in info["keywords"] if kw in teks)
        if cocok > 0:
            skor[nama_kat] = cocok
    if not skor:
        return "Umum"
    return max(skor, key=skor.get)


# ── Scrape satu sumber RSS ─────────────────────────────────────────────────────
def scrape_satu(nama_sumber: str, info: dict) -> list:
    hasil = []
    try:
        resp = requests.get(info["rss"], headers=HEADERS, timeout=10)
        resp.raise_for_status()
        feed = feedparser.parse(resp.content)

        for entry in feed.entries[:MAX_BERITA_PER_SUMBER]:
            judul    = bersihkan_html(getattr(entry, "title", "")).strip()
            url      = getattr(entry, "link", "").strip()
            ringkasan = bersihkan_html(
                getattr(entry, "summary", "") or
                getattr(entry, "description", "")
            )
            gambar   = ambil_gambar(entry)
            waktu    = format_waktu(entry)
            kategori = deteksi_kategori(judul, ringkasan)

            if not judul or not url:
                continue

            hasil.append({
                "judul":      judul,
                "url":        url,
                "ringkasan":  ringkasan,
                "sumber":     nama_sumber,
                "kategori":   kategori,
                "gambar_url": gambar,
                "waktu_pub":  waktu,
            })

        log_scrape(nama_sumber, len(hasil), "ok")

    except requests.exceptions.Timeout:
        log_scrape(nama_sumber, 0, "error", "Timeout")
    except requests.exceptions.ConnectionError:
        log_scrape(nama_sumber, 0, "error", "Connection error")
    except Exception as e:
        log_scrape(nama_sumber, 0, "error", str(e)[:200])

    return hasil


# ── Scrape semua sumber aktif ──────────────────────────────────────────────────
def scrape_semua(sumber_dipilih: list = None, callback=None) -> dict:
    """
    Scrape semua sumber aktif atau hanya yang dipilih.
    callback(nama, status) dipanggil setelah tiap sumber selesai.
    Mengembalikan dict ringkasan: {sumber: jumlah_baru, ...}
    """
    target = {
        nama: info
        for nama, info in SUMBER.items()
        if info["aktif"] and (sumber_dipilih is None or nama in sumber_dipilih)
    }

    ringkasan = {}
    for nama, info in target.items():
        berita = scrape_satu(nama, info)
        baru   = simpan_berita(berita)
        ringkasan[nama] = {"total": len(berita), "baru": baru}

        if callback:
            callback(nama, baru)

        time.sleep(0.5)  # jeda sopan antar request

    return ringkasan


# ── Estimasi waktu baca (menit) ────────────────────────────────────────────────
def estimasi_baca(teks: str) -> int:
    kata = len(teks.split())
    menit = max(1, round(kata / 200))
    return menit
