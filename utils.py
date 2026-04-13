# ═══════════════════════════════════════════════════════════════════════════════
#  utils.py  —  Fungsi-fungsi pembantu
# ═══════════════════════════════════════════════════════════════════════════════

import re
from datetime import datetime, timedelta
from collections import Counter
from config import TEMA


# ── Format waktu relatif ───────────────────────────────────────────────────────
def waktu_relatif(iso_str: str) -> str:
    if not iso_str:
        return "—"
    try:
        t = datetime.fromisoformat(iso_str)
        delta = datetime.now() - t
        if delta < timedelta(minutes=1):
            return "Baru saja"
        elif delta < timedelta(hours=1):
            m = int(delta.total_seconds() / 60)
            return f"{m} menit lalu"
        elif delta < timedelta(days=1):
            h = int(delta.total_seconds() / 3600)
            return f"{h} jam lalu"
        elif delta < timedelta(days=7):
            d = delta.days
            return f"{d} hari lalu"
        else:
            return t.strftime("%d %b %Y")
    except Exception:
        return iso_str[:10]


# ── Format angka ribuan ────────────────────────────────────────────────────────
def fmt_angka(n: int) -> str:
    if n >= 1_000_000:
        return f"{n/1_000_000:.1f}M"
    elif n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)


# ── Potong teks ke panjang tertentu ───────────────────────────────────────────
def potong_teks(teks: str, maks: int = 120) -> str:
    if not teks:
        return ""
    teks = teks.strip()
    if len(teks) <= maks:
        return teks
    return teks[:maks].rsplit(" ", 1)[0] + "…"


# ── Ekstrak kata-kata trending dari daftar berita ─────────────────────────────
STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "dengan", "untuk", "dalam", "ini",
    "itu", "atau", "juga", "akan", "tidak", "ada", "pada", "oleh", "bisa",
    "sudah", "sudah", "telah", "saat", "lebih", "karena", "lagi", "sangat",
    "bagi", "agar", "serta", "namun", "tetapi", "hingga", "setelah", "sebuah",
    "bahwa", "tahun", "tersebut", "pun", "hal", "satu", "tapi", "kini", "masih",
    "ia", "mereka", "kami", "kita", "dia", "belum", "dapat", "harus", "menjadi",
    "antara", "seperti", "tentang", "atas", "baru", "tanpa", "pula", "lain",
    "maka", "bila", "cara", "kata", "salah", "pihak", "per", "dua", "tiga",
}

def trending_keywords(list_berita: list, top_n: int = 10) -> list:
    """Ekstrak kata paling sering muncul dari judul-judul berita."""
    semua_kata = []
    for b in list_berita:
        judul = b.get("judul", "").lower()
        kata  = re.findall(r'\b[a-z]{4,}\b', judul)
        semua_kata.extend(w for w in kata if w not in STOPWORDS)
    counter = Counter(semua_kata)
    return counter.most_common(top_n)


# ── Warna badge kategori ───────────────────────────────────────────────────────
WARNA_KATEGORI = {
    "Politik":       ("#1a3a5c", "#58a6ff"),
    "Ekonomi":       ("#1a3a2a", "#3fb950"),
    "Teknologi":     ("#2a1a3a", "#bc8cff"),
    "Olahraga":      ("#3a2a1a", "#f0883e"),
    "Kesehatan":     ("#1a2a3a", "#39d353"),
    "Pendidikan":    ("#3a3a1a", "#e3b341"),
    "Hiburan":       ("#3a1a2a", "#f778ba"),
    "Internasional": ("#1a3a3a", "#56d364"),
    "Umum":          ("#2a2a2a", "#8b949e"),
}

def warna_kategori(kategori: str) -> tuple:
    return WARNA_KATEGORI.get(kategori, ("#2a2a2a", "#8b949e"))


# ── CSS global aplikasi ────────────────────────────────────────────────────────
def get_css() -> str:
    t = TEMA
    return f"""
    <style>
    /* ── Reset & base ── */
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }}
    .stApp {{
        background: {t['bg_utama']};
        color: {t['teks_utama']};
    }}
    /* Sembunyikan elemen bawaan Streamlit */
    #MainMenu, footer, header {{ visibility: hidden; }}
    .block-container {{ padding-top: 1rem !important; padding-bottom: 2rem !important; }}

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {{
        background: {t['bg_kartu']} !important;
        border-right: 1px solid {t['border']} !important;
    }}
    [data-testid="stSidebar"] * {{ color: {t['teks_utama']} !important; }}

    /* ── Kartu berita ── */
    .kartu-berita {{
        background: {t['bg_kartu']};
        border: 1px solid {t['border']};
        border-radius: 12px;
        padding: 1.1rem 1.2rem;
        margin-bottom: 0.9rem;
        transition: border-color 0.2s, transform 0.15s, box-shadow 0.2s;
        position: relative;
        overflow: hidden;
    }}
    .kartu-berita:hover {{
        border-color: {t['aksen_utama']}66;
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0,0,0,0.4);
    }}
    .kartu-berita::before {{
        content: '';
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 2px;
        background: linear-gradient(90deg, {t['aksen_utama']}, transparent);
        opacity: 0;
        transition: opacity 0.2s;
    }}
    .kartu-berita:hover::before {{ opacity: 1; }}

    /* ── Judul kartu ── */
    .kartu-judul {{
        font-size: 0.95rem;
        font-weight: 700;
        color: {t['teks_utama']};
        line-height: 1.45;
        margin-bottom: 0.45rem;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }}
    .kartu-judul a {{
        color: {t['teks_utama']} !important;
        text-decoration: none !important;
    }}
    .kartu-judul a:hover {{ color: {t['aksen_utama']} !important; }}

    /* ── Ringkasan ── */
    .kartu-ringkasan {{
        font-size: 0.8rem;
        color: {t['teks_redup']};
        line-height: 1.6;
        margin-bottom: 0.7rem;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
    }}

    /* ── Meta info ── */
    .kartu-meta {{
        display: flex;
        align-items: center;
        gap: 0.5rem;
        flex-wrap: wrap;
        font-size: 0.72rem;
        color: {t['teks_redup']};
    }}
    .badge-sumber {{
        background: #1f2937;
        color: {t['aksen_utama']};
        padding: 0.15rem 0.55rem;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.68rem;
        letter-spacing: 0.03em;
    }}
    .badge-kategori {{
        padding: 0.15rem 0.55rem;
        border-radius: 4px;
        font-weight: 600;
        font-size: 0.68rem;
    }}
    .badge-baru {{
        background: {t['aksen_hijau']}22;
        color: {t['aksen_hijau']};
        padding: 0.15rem 0.55rem;
        border-radius: 4px;
        font-size: 0.65rem;
        font-weight: 700;
        letter-spacing: 0.05em;
    }}

    /* ── Gambar kartu ── */
    .kartu-gambar {{
        width: 100%;
        height: 160px;
        object-fit: cover;
        border-radius: 8px;
        margin-bottom: 0.75rem;
        background: {t['border']};
    }}
    .kartu-gambar-placeholder {{
        width: 100%;
        height: 120px;
        background: linear-gradient(135deg, #1f2937, #111827);
        border-radius: 8px;
        margin-bottom: 0.75rem;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 2rem;
        color: {t['teks_sangat_redup']};
    }}

    /* ── Metric card ── */
    .metric-card {{
        background: {t['bg_kartu']};
        border: 1px solid {t['border']};
        border-radius: 12px;
        padding: 1.2rem 1.4rem;
        text-align: center;
    }}
    .metric-nilai {{
        font-size: 2.2rem;
        font-weight: 800;
        line-height: 1;
        margin-bottom: 0.3rem;
        font-family: 'JetBrains Mono', monospace;
    }}
    .metric-label {{
        font-size: 0.78rem;
        color: {t['teks_redup']};
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }}

    /* ── Header banner ── */
    .app-header {{
        background: linear-gradient(135deg, #0d1117 0%, #161b22 50%, #0d1117 100%);
        border: 1px solid {t['border']};
        border-radius: 16px;
        padding: 1.8rem 2rem;
        margin-bottom: 1.5rem;
        position: relative;
        overflow: hidden;
    }}
    .app-header::before {{
        content: '';
        position: absolute;
        top: -50%; left: -20%;
        width: 60%; height: 200%;
        background: radial-gradient(ellipse, {t['aksen_utama']}08 0%, transparent 60%);
        pointer-events: none;
    }}
    .app-header-title {{
        font-size: 1.9rem;
        font-weight: 800;
        color: {t['teks_utama']};
        letter-spacing: -0.03em;
        margin: 0;
    }}
    .app-header-title span {{ color: {t['aksen_utama']}; }}
    .app-header-sub {{
        font-size: 0.82rem;
        color: {t['teks_redup']};
        margin-top: 0.3rem;
    }}

    /* ── Divider ── */
    .divider {{
        height: 1px;
        background: {t['border']};
        margin: 1rem 0;
    }}

    /* ── Section label ── */
    .section-label {{
        font-size: 0.68rem;
        font-weight: 700;
        color: {t['teks_redup']};
        text-transform: uppercase;
        letter-spacing: 0.12em;
        margin-bottom: 0.8rem;
        padding-bottom: 0.4rem;
        border-bottom: 1px solid {t['border']};
    }}

    /* ── Trending tag ── */
    .trending-tag {{
        display: inline-block;
        background: #1f2937;
        border: 1px solid {t['border']};
        color: {t['teks_utama']};
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        font-size: 0.75rem;
        margin: 0.2rem;
        cursor: default;
        transition: border-color 0.15s;
    }}
    .trending-tag:hover {{ border-color: {t['aksen_utama']}; }}

    /* ── Toast notifikasi ── */
    .toast {{
        position: fixed;
        bottom: 1.5rem;
        right: 1.5rem;
        background: {t['bg_kartu']};
        border: 1px solid {t['aksen_hijau']};
        border-radius: 10px;
        padding: 0.8rem 1.2rem;
        color: {t['aksen_hijau']};
        font-size: 0.85rem;
        font-weight: 600;
        z-index: 9999;
        box-shadow: 0 4px 24px rgba(0,0,0,0.5);
    }}

    /* ── Tombol Streamlit ── */
    .stButton button {{
        background: {t['bg_kartu']} !important;
        color: {t['teks_utama']} !important;
        border: 1px solid {t['border']} !important;
        border-radius: 8px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        transition: all 0.15s !important;
    }}
    .stButton button:hover {{
        border-color: {t['aksen_utama']} !important;
        color: {t['aksen_utama']} !important;
    }}
    .stButton [kind="primary"] button,
    button[kind="primary"] {{
        background: {t['aksen_utama']} !important;
        color: #000 !important;
        border-color: {t['aksen_utama']} !important;
    }}

    /* ── Input ── */
    .stTextInput input, .stSelectbox select, .stMultiSelect {{
        background: {t['bg_kartu']} !important;
        border: 1px solid {t['border']} !important;
        color: {t['teks_utama']} !important;
        border-radius: 8px !important;
    }}

    /* ── Tab ── */
    .stTabs [data-baseweb="tab-list"] {{
        background: {t['bg_kartu']};
        border-radius: 10px;
        padding: 0.3rem;
        gap: 0.2rem;
    }}
    .stTabs [data-baseweb="tab"] {{
        background: transparent !important;
        color: {t['teks_redup']} !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: {t['aksen_utama']}18 !important;
        color: {t['aksen_utama']} !important;
    }}

    /* ── Progress bar ── */
    .stProgress .st-bo {{ background-color: {t['aksen_utama']} !important; }}

    /* ── Scrollbar ── */
    ::-webkit-scrollbar {{ width: 6px; }}
    ::-webkit-scrollbar-track {{ background: {t['bg_utama']}; }}
    ::-webkit-scrollbar-thumb {{ background: {t['border']}; border-radius: 3px; }}
    ::-webkit-scrollbar-thumb:hover {{ background: {t['teks_redup']}; }}

    /* ── Empty state ── */
    .empty-state {{
        text-align: center;
        padding: 4rem 2rem;
        color: {t['teks_redup']};
    }}
    .empty-state .icon {{ font-size: 3rem; margin-bottom: 1rem; }}
    .empty-state h3 {{ color: {t['teks_utama']}; margin-bottom: 0.5rem; }}
    .empty-state p {{ font-size: 0.85rem; }}

    /* ── Sidebar nav item ── */
    .nav-item {{
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding: 0.6rem 0.8rem;
        border-radius: 8px;
        font-size: 0.88rem;
        font-weight: 500;
        color: {t['teks_redup']};
        cursor: pointer;
        transition: all 0.15s;
        margin-bottom: 0.2rem;
    }}
    .nav-item:hover, .nav-item.active {{
        background: {t['aksen_utama']}15;
        color: {t['aksen_utama']};
    }}

    /* ── Bookmark button ── */
    .btn-bookmark {{
        background: none;
        border: 1px solid {t['border']};
        border-radius: 6px;
        padding: 0.2rem 0.6rem;
        font-size: 0.75rem;
        color: {t['teks_redup']};
        cursor: pointer;
        transition: all 0.15s;
    }}
    .btn-bookmark:hover {{
        border-color: {t['aksen_kuning']};
        color: {t['aksen_kuning']};
    }}
    </style>
    """
