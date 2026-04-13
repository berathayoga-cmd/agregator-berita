# ═══════════════════════════════════════════════════════════════════════════════
#  app.py  —  Aplikasi utama Agregator Berita Indonesia
#             Jalankan: streamlit run app.py
# ═══════════════════════════════════════════════════════════════════════════════

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# Modul lokal
from config import APP_NAME, APP_VERSION, SUMBER, KATEGORI, TEMA, DEFAULT_TAMPIL
from database import (
    init_db, ambil_berita, hitung_berita,
    statistik_sumber, statistik_kategori, berita_per_jam,
    tambah_bookmark, hapus_bookmark, cek_bookmark, ambil_bookmark,
    tambah_histori, berita_terpopuler, ambil_log_scrape, hapus_berita_lama,
    buat_id,
)
from scraper import scrape_semua
from utils import (
    waktu_relatif, potong_teks, trending_keywords,
    warna_kategori, get_css, fmt_angka,
)

# ── Konfigurasi halaman ───────────────────────────────────────────────────────
st.set_page_config(
    page_title=f"{APP_NAME} — Agregator Berita Indonesia",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Injeksi CSS global ────────────────────────────────────────────────────────
st.markdown(get_css(), unsafe_allow_html=True)

# ── Inisialisasi database ─────────────────────────────────────────────────────
init_db()

# ── Session state ─────────────────────────────────────────────────────────────
def init_state():
    defaults = {
        "halaman":         "beranda",
        "page_num":        0,
        "filter_sumber":   list(SUMBER.keys()),
        "filter_kategori": "Semua",
        "kata_kunci":      "",
        "sedang_scrape":   False,
        "notif":           "",
        "jumlah_tampil":   DEFAULT_TAMPIL,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

init_state()


# ══════════════════════════════════════════════════════════════════════════════
#  KOMPONEN UI
# ══════════════════════════════════════════════════════════════════════════════

def render_kartu_berita(b: dict, show_gambar: bool = True):
    """Render satu kartu berita."""
    bid      = b["id"]
    judul    = b.get("judul", "")
    url      = b.get("url", "#")
    ringkasan = potong_teks(b.get("ringkasan", ""), 140)
    sumber   = b.get("sumber", "")
    kategori = b.get("kategori", "Umum")
    waktu    = waktu_relatif(b.get("waktu_pub", ""))
    gambar   = b.get("gambar_url", "")
    bg_kat, warna_kat = warna_kategori(kategori)

    # Tandai sudah dibaca
    tambah_histori(bid)

    # Gambar
    gambar_html = ""
    if show_gambar:
        if gambar and gambar.startswith("http"):
            gambar_html = f'<img class="kartu-gambar" src="{gambar}" onerror="this.style.display=\'none\'" loading="lazy">'
        else:
            icon_kat = KATEGORI.get(kategori, {}).get("icon", "📰")
            gambar_html = f'<div class="kartu-gambar-placeholder">{icon_kat}</div>'

    st.markdown(f"""
        <div class="kartu-berita">
            {gambar_html}
            <div class="kartu-judul">
                <a href="{url}" target="_blank">{judul}</a>
            </div>
            {'<div class="kartu-ringkasan">' + ringkasan + '</div>' if ringkasan else ''}
            <div class="kartu-meta">
                <span class="badge-sumber">{sumber}</span>
                <span class="badge-kategori" style="background:{bg_kat};color:{warna_kat}">
                    {KATEGORI.get(kategori,{}).get('icon','📌')} {kategori}
                </span>
                <span>🕐 {waktu}</span>
            </div>
        </div>
    """, unsafe_allow_html=True)

    # Tombol bookmark
    col_bm, col_share = st.columns([1, 1])
    with col_bm:
        is_saved = cek_bookmark(bid)
        label = "🔖 Tersimpan" if is_saved else "🔖 Simpan"
        if st.button(label, key=f"bm_{bid}", use_container_width=True):
            if is_saved:
                hapus_bookmark(bid)
                st.toast("Bookmark dihapus", icon="🗑️")
            else:
                tambah_bookmark(bid)
                st.toast("Disimpan ke bookmark!", icon="🔖")
            st.rerun()
    with col_share:
        st.link_button("🔗 Baca", url, use_container_width=True)


def render_kartu_berita_horizontal(b: dict):
    """Kartu berita gaya daftar (lebih kompak)."""
    bid      = b["id"]
    judul    = b.get("judul", "")
    url      = b.get("url", "#")
    sumber   = b.get("sumber", "")
    kategori = b.get("kategori", "Umum")
    waktu    = waktu_relatif(b.get("waktu_pub", ""))
    bg_kat, warna_kat = warna_kategori(kategori)
    is_saved = cek_bookmark(bid)

    tambah_histori(bid)

    st.markdown(f"""
        <div class="kartu-berita" style="padding:0.9rem 1.1rem;">
            <div class="kartu-judul">
                <a href="{url}" target="_blank">{judul}</a>
            </div>
            <div class="kartu-meta" style="margin-top:0.4rem;">
                <span class="badge-sumber">{sumber}</span>
                <span class="badge-kategori" style="background:{bg_kat};color:{warna_kat}">
                    {KATEGORI.get(kategori,{}).get('icon','📌')} {kategori}
                </span>
                <span>🕐 {waktu}</span>
                {'<span class="badge-baru">TERSIMPAN</span>' if is_saved else ''}
            </div>
        </div>
    """, unsafe_allow_html=True)


def render_metric(nilai, label, warna=None, icon=""):
    warna = warna or TEMA["aksen_utama"]
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-nilai" style="color:{warna}">{icon}{nilai}</div>
            <div class="metric-label">{label}</div>
        </div>
    """, unsafe_allow_html=True)


def render_section_label(teks: str):
    st.markdown(f'<div class="section-label">{teks}</div>', unsafe_allow_html=True)


def render_empty(icon, judul, pesan):
    st.markdown(f"""
        <div class="empty-state">
            <div class="icon">{icon}</div>
            <h3>{judul}</h3>
            <p>{pesan}</p>
        </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════

def render_sidebar():
    with st.sidebar:
        # Logo
        st.markdown(f"""
            <div style="padding:1rem 0 0.5rem; text-align:center;">
                <div style="font-size:2.2rem">📰</div>
                <div style="font-size:1.3rem;font-weight:800;color:{TEMA['teks_utama']};letter-spacing:-0.03em">
                    {APP_NAME}
                </div>
                <div style="font-size:0.7rem;color:{TEMA['teks_redup']};margin-top:0.2rem">
                    v{APP_VERSION} · Agregator Berita Indonesia
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # Navigasi
        render_section_label("NAVIGASI")
        nav_items = [
            ("beranda",    "🏠", "Beranda"),
            ("bookmark",   "🔖", "Tersimpan"),
            ("statistik",  "📊", "Statistik"),
            ("pengaturan", "⚙️",  "Pengaturan"),
        ]
        for key, icon, label in nav_items:
            aktif = st.session_state.halaman == key
            style = f"background:{TEMA['aksen_utama']}18;color:{TEMA['aksen_utama']};" if aktif else ""
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{key}",
                use_container_width=True,
            ):
                st.session_state.halaman = key
                st.session_state.page_num = 0
                st.rerun()

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # Filter sumber
        render_section_label("SUMBER BERITA")
        sumber_dipilih = st.multiselect(
            label="",
            options=list(SUMBER.keys()),
            default=st.session_state.filter_sumber,
            key="ms_sumber",
            label_visibility="collapsed",
        )
        st.session_state.filter_sumber = sumber_dipilih

        # Filter kategori
        render_section_label("KATEGORI")
        kat_options = list(KATEGORI.keys())
        kat_icons   = [KATEGORI[k]["icon"] for k in kat_options]
        kat_labels  = [f"{KATEGORI[k]['icon']} {k}" for k in kat_options]
        kat_idx = kat_options.index(st.session_state.filter_kategori) if st.session_state.filter_kategori in kat_options else 0
        pilih_kat = st.selectbox(
            label="",
            options=kat_options,
            index=kat_idx,
            format_func=lambda k: f"{KATEGORI[k]['icon']} {k}",
            key="sel_kat",
            label_visibility="collapsed",
        )
        st.session_state.filter_kategori = pilih_kat

        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

        # Tombol refresh
        render_section_label("PERBARUI BERITA")
        if st.button("🔄  Ambil Berita Terbaru", use_container_width=True, type="primary"):
            jalankan_scrape()

        # Info terakhir diperbarui
        log = ambil_log_scrape(1)
        if log:
            waktu_log = waktu_relatif(log[0]["waktu"])
            st.markdown(
                f'<div style="font-size:0.7rem;color:{TEMA["teks_redup"]};text-align:center;margin-top:0.4rem">'
                f'Terakhir diperbarui: {waktu_log}</div>',
                unsafe_allow_html=True,
            )

        st.markdown('<div class="divider" style="margin-top:auto"></div>', unsafe_allow_html=True)
        st.markdown(
            f'<div style="font-size:0.68rem;color:{TEMA["teks_sangat_redup"]};text-align:center;padding-bottom:0.5rem">'
            f'© 2024 {APP_NAME} · Dibuat dengan Python & Streamlit</div>',
            unsafe_allow_html=True,
        )


# ══════════════════════════════════════════════════════════════════════════════
#  SCRAPING
# ══════════════════════════════════════════════════════════════════════════════

def jalankan_scrape():
    sumber_aktif = st.session_state.filter_sumber or list(SUMBER.keys())

    progress_bar = st.progress(0, text="Memulai pengambilan berita…")
    status_text  = st.empty()
    total        = len(sumber_aktif)
    selesai      = [0]
    total_baru   = [0]

    def cb(nama, baru):
        selesai[0] += 1
        total_baru[0] += baru
        pct = selesai[0] / total
        progress_bar.progress(pct, text=f"Mengambil dari {nama}… ({selesai[0]}/{total})")

    with st.spinner(""):
        scrape_semua(sumber_aktif, callback=cb)

    progress_bar.empty()
    status_text.empty()

    if total_baru[0] > 0:
        st.success(f"✅ {total_baru[0]} berita baru berhasil diambil!")
    else:
        st.info("ℹ️ Tidak ada berita baru. Semua sudah up-to-date.")

    st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  HALAMAN: BERANDA
# ══════════════════════════════════════════════════════════════════════════════

def halaman_beranda():
    # ── Header ────────────────────────────────────────────────────────────────
    st.markdown(f"""
        <div class="app-header">
            <h1 class="app-header-title">📰 <span>{APP_NAME}</span></h1>
            <div class="app-header-sub">
                Agregator berita Indonesia terkini · {datetime.now().strftime("%A, %d %B %Y · %H:%M WIB")}
            </div>
        </div>
    """, unsafe_allow_html=True)

    # ── Search bar ─────────────────────────────────────────────────────────────
    col_search, col_view = st.columns([5, 1])
    with col_search:
        kw = st.text_input(
            label="",
            value=st.session_state.kata_kunci,
            placeholder="🔍  Cari berita… (judul atau isi ringkasan)",
            label_visibility="collapsed",
            key="input_search",
        )
        if kw != st.session_state.kata_kunci:
            st.session_state.kata_kunci = kw
            st.session_state.page_num = 0
    with col_view:
        mode_tampil = st.selectbox(
            label="",
            options=["Grid", "Daftar"],
            label_visibility="collapsed",
            key="mode_tampil",
        )

    # ── Statistik cepat ────────────────────────────────────────────────────────
    total_berita = hitung_berita(
        sumber=st.session_state.filter_sumber or None,
        kategori=st.session_state.filter_kategori,
        kata_kunci=st.session_state.kata_kunci,
    )
    stat_sumber = statistik_sumber()
    total_sumber = len(stat_sumber)
    bm_count = len(ambil_bookmark())

    c1, c2, c3, c4 = st.columns(4)
    with c1: render_metric(fmt_angka(total_berita), "Total Berita", TEMA["aksen_utama"], "")
    with c2: render_metric(total_sumber, "Sumber Aktif", TEMA["aksen_hijau"], "")
    with c3: render_metric(len(set(KATEGORI.keys())-{0}), "Kategori", TEMA["aksen_kuning"], "")
    with c4: render_metric(bm_count, "Tersimpan", "#f778ba", "")

    st.markdown('<div style="margin:1.2rem 0 0.5rem"></div>', unsafe_allow_html=True)

    # ── Trending keywords ──────────────────────────────────────────────────────
    berita_trending = ambil_berita(
        sumber=st.session_state.filter_sumber or None,
        limit=100
    )
    if berita_trending:
        trending = trending_keywords(berita_trending, top_n=12)
        if trending:
            render_section_label("🔥 TRENDING")
            warna_sg = TEMA["teks_sangat_redup"]
            tags_html = "".join(
                f'<span class="trending-tag">#{kata} <small style="color:{warna_sg}">{n}</small></span>'
                for kata, n in trending
            )
            st.markdown(f'<div style="margin-bottom:1.2rem">{tags_html}</div>', unsafe_allow_html=True)

    # ── Daftar berita ──────────────────────────────────────────────────────────
    render_section_label(
        f"📋 BERITA TERKINI"
        + (f" · Kata kunci: '{st.session_state.kata_kunci}'" if st.session_state.kata_kunci else "")
        + (f" · {st.session_state.filter_kategori}" if st.session_state.filter_kategori != "Semua" else "")
    )

    per_hal = st.session_state.jumlah_tampil
    offset  = st.session_state.page_num * per_hal

    berita = ambil_berita(
        sumber=st.session_state.filter_sumber or None,
        kategori=st.session_state.filter_kategori,
        kata_kunci=st.session_state.kata_kunci,
        limit=per_hal,
        offset=offset,
    )

    if not berita:
        if total_berita == 0 and not st.session_state.kata_kunci:
            render_empty(
                "📡", "Belum ada berita",
                "Klik 'Ambil Berita Terbaru' di sidebar untuk mulai mengambil berita."
            )
        else:
            render_empty(
                "🔍", "Tidak ada hasil",
                "Coba kata kunci lain atau ubah filter kategori/sumber."
            )
        return

    # ── Tampilkan kartu ────────────────────────────────────────────────────────
    if mode_tampil == "Grid":
        n_cols = 3
        rows = [berita[i:i+n_cols] for i in range(0, len(berita), n_cols)]
        for row in rows:
            cols = st.columns(n_cols)
            for col, b in zip(cols, row):
                with col:
                    render_kartu_berita(b, show_gambar=True)
    else:
        for b in berita:
            render_kartu_berita_horizontal(b)

    # ── Paginasi ───────────────────────────────────────────────────────────────
    total_hal = max(1, -(-total_berita // per_hal))
    hal_saat_ini = st.session_state.page_num + 1

    if total_hal > 1:
        st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)
        col_prev, col_info, col_next = st.columns([1, 3, 1])
        with col_prev:
            if st.button("← Sebelumnya", disabled=(hal_saat_ini <= 1), use_container_width=True):
                st.session_state.page_num -= 1
                st.rerun()
        with col_info:
            st.markdown(
                f'<div style="text-align:center;padding:0.6rem;color:{TEMA["teks_redup"]};font-size:0.85rem">'
                f'Halaman <b style="color:{TEMA["teks_utama"]}">{hal_saat_ini}</b> dari '
                f'<b style="color:{TEMA["teks_utama"]}">{total_hal}</b> '
                f'&nbsp;·&nbsp; {total_berita} berita ditemukan</div>',
                unsafe_allow_html=True,
            )
        with col_next:
            if st.button("Selanjutnya →", disabled=(hal_saat_ini >= total_hal), use_container_width=True):
                st.session_state.page_num += 1
                st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  HALAMAN: BOOKMARK
# ══════════════════════════════════════════════════════════════════════════════

def halaman_bookmark():
    st.markdown(f"""
        <div class="app-header">
            <h1 class="app-header-title">🔖 Berita <span>Tersimpan</span></h1>
            <div class="app-header-sub">Koleksi berita yang kamu simpan untuk dibaca nanti</div>
        </div>
    """, unsafe_allow_html=True)

    daftar = ambil_bookmark()

    if not daftar:
        render_empty(
            "🔖", "Belum ada berita tersimpan",
            "Klik tombol 'Simpan' di kartu berita mana saja untuk menyimpannya di sini."
        )
        return

    render_section_label(f"📚 {len(daftar)} BERITA TERSIMPAN")

    col_cari, col_hapus = st.columns([4, 1])
    with col_cari:
        cari_bm = st.text_input("", placeholder="🔍 Cari di bookmark…", label_visibility="collapsed")
    with col_hapus:
        pass  # bisa tambah fitur hapus semua

    if cari_bm:
        daftar = [b for b in daftar if cari_bm.lower() in b["judul"].lower()]

    cols = st.columns(2)
    for i, b in enumerate(daftar):
        with cols[i % 2]:
            render_kartu_berita(b, show_gambar=False)


# ══════════════════════════════════════════════════════════════════════════════
#  HALAMAN: STATISTIK
# ══════════════════════════════════════════════════════════════════════════════

def halaman_statistik():
    st.markdown(f"""
        <div class="app-header">
            <h1 class="app-header-title">📊 <span>Statistik</span> Berita</h1>
            <div class="app-header-sub">Analisis data berita yang telah dikumpulkan</div>
        </div>
    """, unsafe_allow_html=True)

    stat_s  = statistik_sumber()
    stat_k  = statistik_kategori()
    per_jam = berita_per_jam()
    populer = berita_terpopuler(5)

    if not stat_s:
        render_empty("📊", "Belum ada data", "Ambil berita terlebih dahulu untuk melihat statistik.")
        return

    total = sum(s["jumlah"] for s in stat_s)

    # ── Metrik ringkasan ────────────────────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1: render_metric(fmt_angka(total), "Total Berita", TEMA["aksen_utama"])
    with c2: render_metric(len(stat_s), "Sumber Aktif", TEMA["aksen_hijau"])
    with c3: render_metric(len(stat_k), "Kategori", TEMA["aksen_kuning"])
    with c4: render_metric(fmt_angka(len(ambil_bookmark())), "Tersimpan", "#f778ba")

    st.markdown('<div style="height:1.5rem"></div>', unsafe_allow_html=True)

    # ── Chart baris 1 ───────────────────────────────────────────────────────────
    col_l, col_r = st.columns(2)

    with col_l:
        render_section_label("📌 DISTRIBUSI PER SUMBER")
        df_s = pd.DataFrame(stat_s)
        fig  = px.bar(
            df_s, x="sumber", y="jumlah",
            color="jumlah",
            color_continuous_scale=[[0, "#1f2937"], [1, TEMA["aksen_utama"]]],
            labels={"sumber": "Sumber", "jumlah": "Jumlah Berita"},
        )
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEMA["teks_redup"], size=11),
            showlegend=False,
            coloraxis_showscale=False,
            margin=dict(l=0, r=0, t=10, b=0),
            xaxis=dict(gridcolor=TEMA["border"], tickangle=-20),
            yaxis=dict(gridcolor=TEMA["border"]),
            height=280,
        )
        fig.update_traces(marker_line_width=0)
        st.plotly_chart(fig, use_container_width=True)

    with col_r:
        render_section_label("🏷️ DISTRIBUSI KATEGORI")
        df_k = pd.DataFrame(stat_k)
        fig2 = px.pie(
            df_k, names="kategori", values="jumlah",
            hole=0.55,
            color_discrete_sequence=px.colors.qualitative.Set3,
        )
        fig2.update_traces(textposition="outside", textinfo="label+percent")
        fig2.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEMA["teks_redup"], size=10),
            showlegend=False,
            margin=dict(l=0, r=0, t=10, b=0),
            height=280,
        )
        st.plotly_chart(fig2, use_container_width=True)

    # ── Chart aktivitas per jam ─────────────────────────────────────────────────
    if per_jam:
        render_section_label("⏱️ AKTIVITAS PENGAMBILAN BERITA (24 JAM TERAKHIR)")
        df_j = pd.DataFrame(per_jam)
        fig3 = go.Figure()
        fig3.add_trace(go.Scatter(
            x=df_j["jam"], y=df_j["jumlah"],
            mode="lines+markers",
            line=dict(color=TEMA["aksen_utama"], width=2),
            marker=dict(size=6, color=TEMA["aksen_utama"]),
            fill="tozeroy",
            fillcolor=f"{TEMA['aksen_utama']}18",
        ))
        fig3.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEMA["teks_redup"], size=11),
            margin=dict(l=0, r=0, t=10, b=0),
            xaxis=dict(gridcolor=TEMA["border"], tickangle=-30),
            yaxis=dict(gridcolor=TEMA["border"]),
            height=220,
            showlegend=False,
        )
        st.plotly_chart(fig3, use_container_width=True)

    # ── Tabel sumber ───────────────────────────────────────────────────────────
    render_section_label("📋 DETAIL PER SUMBER")
    df_detail = pd.DataFrame(stat_s)
    df_detail.columns = ["Sumber", "Jumlah Berita", "Terakhir Diperbarui"]
    df_detail["Terakhir Diperbarui"] = df_detail["Terakhir Diperbarui"].apply(waktu_relatif)
    st.dataframe(
        df_detail,
        use_container_width=True,
        hide_index=True,
    )

    # ── Berita terpopuler ──────────────────────────────────────────────────────
    if populer:
        render_section_label("🔥 BERITA PALING SERING DIBACA")
        for i, b in enumerate(populer, 1):
            st.markdown(f"""
                <div class="kartu-berita" style="padding:0.7rem 1rem;">
                    <div style="display:flex;align-items:center;gap:0.8rem;">
                        <span style="font-size:1.2rem;font-weight:800;color:{TEMA['teks_sangat_redup']};
                              min-width:1.5rem;text-align:center;font-family:'JetBrains Mono',monospace">
                            {i:02d}
                        </span>
                        <div>
                            <div class="kartu-judul" style="margin-bottom:0.2rem">
                                <a href="{b['url']}" target="_blank">{b['judul']}</a>
                            </div>
                            <div class="kartu-meta">
                                <span class="badge-sumber">{b['sumber']}</span>
                                <span>👁️ {b['dibaca']} kali dibaca</span>
                            </div>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  HALAMAN: PENGATURAN
# ══════════════════════════════════════════════════════════════════════════════

def halaman_pengaturan():
    st.markdown(f"""
        <div class="app-header">
            <h1 class="app-header-title">⚙️ <span>Pengaturan</span></h1>
            <div class="app-header-sub">Konfigurasi sumber berita dan preferensi tampilan</div>
        </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📡 Sumber Berita", "🎨 Tampilan", "🛠️ Data & Log"])

    # ── Tab 1: Sumber ──────────────────────────────────────────────────────────
    with tab1:
        render_section_label("DAFTAR SUMBER RSS")
        st.markdown(
            f'<p style="font-size:0.85rem;color:{TEMA["teks_redup"]};margin-bottom:1rem">'
            f'Berikut daftar sumber berita yang tersedia. Semua sumber menggunakan RSS feed resmi.</p>',
            unsafe_allow_html=True,
        )
        for nama, info in SUMBER.items():
            with st.container():
                c1, c2, c3 = st.columns([1, 4, 2])
                with c1:
                    st.markdown(
                        f'<div style="font-size:1.8rem;text-align:center">{info["logo"]}</div>',
                        unsafe_allow_html=True,
                    )
                with c2:
                    st.markdown(
                        f'<div style="font-weight:700;color:{TEMA["teks_utama"]}">{nama}</div>'
                        f'<div style="font-size:0.75rem;color:{TEMA["teks_redup"]};'
                        f'font-family:monospace;overflow:hidden;text-overflow:ellipsis">'
                        f'{info["rss"]}</div>',
                        unsafe_allow_html=True,
                    )
                with c3:
                    st.markdown(
                        f'<div style="text-align:right;padding-top:0.3rem">'
                        f'<span style="background:{info["warna"]}22;color:{info["warna"]};'
                        f'padding:0.2rem 0.7rem;border-radius:999px;font-size:0.72rem;font-weight:600">'
                        f'● AKTIF</span></div>',
                        unsafe_allow_html=True,
                    )
                st.markdown('<div class="divider" style="margin:0.6rem 0"></div>', unsafe_allow_html=True)

    # ── Tab 2: Tampilan ────────────────────────────────────────────────────────
    with tab2:
        render_section_label("PREFERENSI TAMPILAN")
        col1, col2 = st.columns(2)
        with col1:
            jumlah = st.select_slider(
                "Jumlah berita per halaman:",
                options=[6, 9, 12, 15, 18, 24],
                value=st.session_state.jumlah_tampil,
            )
            if jumlah != st.session_state.jumlah_tampil:
                st.session_state.jumlah_tampil = jumlah
                st.success("✅ Pengaturan disimpan")
        with col2:
            st.markdown(
                f'<div class="kartu-berita" style="padding:1rem">'
                f'<div style="font-size:0.8rem;color:{TEMA["teks_redup"]};margin-bottom:0.3rem">Preview kartu:</div>'
                f'<div class="kartu-judul">Contoh judul berita terkini yang menarik</div>'
                f'<div class="kartu-ringkasan">Ini adalah ringkasan berita contoh yang menunjukkan bagaimana teks tampil di kartu berita.</div>'
                f'<div class="kartu-meta"><span class="badge-sumber">Sumber</span> <span>🕐 5 menit lalu</span></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

    # ── Tab 3: Data & Log ──────────────────────────────────────────────────────
    with tab3:
        render_section_label("MANAJEMEN DATA")
        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown(
                f'<div class="kartu-berita"><b>🗑️ Hapus Berita Lama</b>'
                f'<p style="font-size:0.82rem;color:{TEMA["teks_redup"]};margin:0.5rem 0">'
                f'Hapus berita yang lebih lama dari batas hari yang ditentukan.</p></div>',
                unsafe_allow_html=True,
            )
            hari_hapus = st.number_input("Hapus berita lebih dari (hari):", min_value=1, max_value=30, value=7)
            if st.button("🗑️ Hapus Sekarang", use_container_width=True):
                hapus_berita_lama(hari_hapus)
                st.success(f"✅ Berita lebih dari {hari_hapus} hari telah dihapus.")
                st.rerun()

        with col_b:
            st.markdown(
                f'<div class="kartu-berita"><b>📥 Export Data</b>'
                f'<p style="font-size:0.82rem;color:{TEMA["teks_redup"]};margin:0.5rem 0">'
                f'Unduh data berita dalam format CSV.</p></div>',
                unsafe_allow_html=True,
            )
            if st.button("📥 Export ke CSV", use_container_width=True):
                semua = ambil_berita(limit=9999)
                if semua:
                    df_exp = pd.DataFrame(semua)[["judul", "sumber", "kategori", "waktu_pub", "url"]]
                    csv = df_exp.to_csv(index=False).encode("utf-8")
                    st.download_button(
                        label="💾 Download CSV",
                        data=csv,
                        file_name=f"beritaku_export_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )

        render_section_label("📋 LOG SCRAPING TERBARU")
        log_data = ambil_log_scrape(15)
        if log_data:
            df_log = pd.DataFrame(log_data)[["waktu", "sumber", "jumlah", "status", "pesan"]]
            df_log["waktu"]  = df_log["waktu"].apply(waktu_relatif)
            df_log["status"] = df_log["status"].apply(
                lambda s: "✅ OK" if s == "ok" else "❌ Error"
            )
            df_log.columns = ["Waktu", "Sumber", "Jumlah", "Status", "Keterangan"]
            st.dataframe(df_log, use_container_width=True, hide_index=True)
        else:
            st.info("Belum ada log scraping.")

        render_section_label("ℹ️ TENTANG APLIKASI")
        st.markdown(f"""
            <div class="kartu-berita">
                <table style="width:100%;font-size:0.85rem;border-collapse:collapse">
                    <tr>
                        <td style="color:{TEMA['teks_redup']};padding:0.3rem 0;width:40%">Nama Aplikasi</td>
                        <td style="color:{TEMA['teks_utama']};font-weight:600">{APP_NAME} v{APP_VERSION}</td>
                    </tr>
                    <tr>
                        <td style="color:{TEMA['teks_redup']};padding:0.3rem 0">Bahasa</td>
                        <td style="color:{TEMA['teks_utama']};font-weight:600">Python 3.x</td>
                    </tr>
                    <tr>
                        <td style="color:{TEMA['teks_redup']};padding:0.3rem 0">Framework UI</td>
                        <td style="color:{TEMA['teks_utama']};font-weight:600">Streamlit</td>
                    </tr>
                    <tr>
                        <td style="color:{TEMA['teks_redup']};padding:0.3rem 0">Database</td>
                        <td style="color:{TEMA['teks_utama']};font-weight:600">SQLite (bawaan Python)</td>
                    </tr>
                    <tr>
                        <td style="color:{TEMA['teks_redup']};padding:0.3rem 0">Library</td>
                        <td style="color:{TEMA['teks_utama']};font-weight:600">feedparser, requests, BeautifulSoup4, plotly, pandas</td>
                    </tr>
                    <tr>
                        <td style="color:{TEMA['teks_redup']};padding:0.3rem 0">Sumber Berita</td>
                        <td style="color:{TEMA['teks_utama']};font-weight:600">{', '.join(SUMBER.keys())}</td>
                    </tr>
                </table>
            </div>
        """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  ROUTER UTAMA
# ══════════════════════════════════════════════════════════════════════════════

def main():
    render_sidebar()

    halaman = st.session_state.halaman
    if halaman == "beranda":
        halaman_beranda()
    elif halaman == "bookmark":
        halaman_bookmark()
    elif halaman == "statistik":
        halaman_statistik()
    elif halaman == "pengaturan":
        halaman_pengaturan()
    else:
        halaman_beranda()


if __name__ == "__main__":
    main()
