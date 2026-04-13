# ═══════════════════════════════════════════════════════════════════════════════
#  config.py  —  Konfigurasi utama aplikasi Agregator Berita Indonesia
# ═══════════════════════════════════════════════════════════════════════════════

APP_NAME    = "BeritaKu"
APP_VERSION = "1.0.0"
APP_DESC    = "Agregator Berita Indonesia — Powered by Python & Streamlit"
DB_PATH     = "berita.db"
MAX_BERITA_PER_SUMBER = 30
CACHE_TTL_MENIT       = 30          # cache scraping (menit)
DEFAULT_TAMPIL        = 12          # jumlah kartu per halaman default

# ── Sumber berita (RSS feed) ───────────────────────────────────────────────────
SUMBER = {
    "Antara News": {
        "rss": "https://www.antaranews.com/rss/terkini.rss",
        "logo": "🏛️",
        "warna": "#c0392b",
        "aktif": True,
    },
    "Detik": {
        "rss": "https://rss.detik.com/index.php/detikcom",
        "logo": "📡",
        "warna": "#e74c3c",
        "aktif": True,
    },
    "Republika": {
        "rss": "https://www.republika.co.id/rss",
        "logo": "📰",
        "warna": "#27ae60",
        "aktif": True,
    },
    "Liputan6": {
        "rss": "https://www.liputan6.com/rss",
        "logo": "📺",
        "warna": "#2980b9",
        "aktif": True,
    },
    "Tempo": {
        "rss": "https://rss.tempo.co/",
        "logo": "⏱️",
        "warna": "#8e44ad",
        "aktif": True,
    },
    "Kompas": {
        "rss": "https://rss.kompas.com/",
        "logo": "🗞️",
        "warna": "#d35400",
        "aktif": True,
    },
}

# ── Kategori & kata kunci ──────────────────────────────────────────────────────
KATEGORI = {
    "Semua":         {"icon": "🌐", "keywords": []},
    "Politik":       {"icon": "🏛️",  "keywords": ["presiden","dpr","politik","pemerintah","menteri","pemilu","partai","kpu","mahkamah"]},
    "Ekonomi":       {"icon": "💹",  "keywords": ["ekonomi","rupiah","saham","inflasi","investasi","bank","kurs","ekspor","impor","bisnis","ihsg","pajak"]},
    "Teknologi":     {"icon": "💻",  "keywords": ["teknologi","digital","ai","artificial intelligence","internet","aplikasi","startup","gadget","software","robot","data"]},
    "Olahraga":      {"icon": "⚽",  "keywords": ["bola","sepak","timnas","liga","basket","bulutangkis","voli","atletik","olimpiade","piala","turnamen"]},
    "Kesehatan":     {"icon": "🏥",  "keywords": ["kesehatan","penyakit","virus","vaksin","rumah sakit","dokter","obat","covid","pandemi","medis"]},
    "Pendidikan":    {"icon": "🎓",  "keywords": ["pendidikan","sekolah","kampus","universitas","mahasiswa","siswa","ujian","beasiswa","kurikulum","guru"]},
    "Hiburan":       {"icon": "🎬",  "keywords": ["film","musik","artis","selebriti","konser","drama","sinetron","hiburan","acara","budaya"]},
    "Internasional": {"icon": "🌍",  "keywords": ["dunia","internasional","global","luar negeri","pbb","nato","as","china","eropa","timur tengah"]},
}

# ── Warna tema UI ─────────────────────────────────────────────────────────────
TEMA = {
    "bg_utama":      "#0d1117",
    "bg_kartu":      "#161b22",
    "bg_sidebar":    "#0d1117",
    "border":        "#30363d",
    "aksen_utama":   "#58a6ff",
    "aksen_hijau":   "#3fb950",
    "aksen_merah":   "#f85149",
    "aksen_kuning":  "#d29922",
    "teks_utama":    "#e6edf3",
    "teks_redup":    "#8b949e",
    "teks_sangat_redup": "#484f58",
}
