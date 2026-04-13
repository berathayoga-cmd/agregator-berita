# 📰 BeritaKu — Agregator Berita Indonesia

> Website agregator berita terkini Indonesia, dibangun **100% dengan Python**.  
> Tidak ada HTML, CSS manual, atau JavaScript — semuanya Python + Streamlit.

---

## ✨ Fitur Utama

| Fitur | Keterangan |
|-------|-----------|
| 📡 Multi-sumber | Ambil berita dari 6 portal berita Indonesia sekaligus |
| 🏷️ Kategori Otomatis | Berita terdeteksi kategorinya secara otomatis (Politik, Ekonomi, dll) |
| 🔍 Pencarian | Cari berita berdasarkan kata kunci di judul maupun ringkasan |
| 🔖 Bookmark | Simpan berita favorit untuk dibaca nanti |
| 📊 Statistik | Dashboard analitik dengan grafik interaktif (Plotly) |
| 📄 Paginasi | Navigasi halaman berita dengan mudah |
| 💾 Export CSV | Unduh seluruh data berita ke file CSV |
| 🗄️ Database | Penyimpanan permanen menggunakan SQLite |
| 🔥 Trending | Tampilkan kata-kata yang paling banyak muncul di berita hari ini |
| 📋 Log Scraping | Pantau riwayat pengambilan berita per sumber |

---

## 🗂️ Struktur Proyek

```
agregator_berita/
├── app.py            ← Aplikasi utama Streamlit (UI & routing halaman)
├── scraper.py        ← Engine pengambilan berita via RSS feed
├── database.py       ← Semua operasi database SQLite
├── utils.py          ← Helper: format waktu, CSS, trending kata kunci
├── config.py         ← Konfigurasi: sumber berita, kategori, warna tema
├── requirements.txt  ← Daftar library yang dibutuhkan
├── berita.db         ← Database SQLite (dibuat otomatis saat pertama run)
└── README.md         ← Dokumentasi ini
```

---

## 🚀 Cara Menjalankan

### 1. Pastikan Python sudah terinstal
```bash
python --version   # minimal Python 3.9
```

### 2. Instal semua library
```bash
pip install -r requirements.txt
```

### 3. Jalankan aplikasi
```bash
streamlit run app.py
```

### 4. Buka browser
Streamlit otomatis membuka browser di:
```
http://localhost:8501
```

---

## 📖 Cara Menggunakan

1. **Ambil Berita** — Klik tombol "🔄 Ambil Berita Terbaru" di sidebar kiri
2. **Filter** — Pilih sumber berita dan kategori yang diinginkan
3. **Cari** — Ketik kata kunci di kolom pencarian
4. **Simpan** — Klik "🔖 Simpan" di kartu berita untuk menyimpan ke bookmark
5. **Statistik** — Buka menu "📊 Statistik" untuk melihat analitik data berita
6. **Export** — Di menu "⚙️ Pengaturan" → Tab "Data & Log" → Export ke CSV

---

## 🛠️ Teknologi yang Digunakan

| Library | Fungsi |
|---------|--------|
| **Streamlit** | Framework tampilan website (front-end + back-end) |
| **feedparser** | Parsing RSS feed dari portal berita |
| **requests** | Mengambil data dari internet (HTTP request) |
| **BeautifulSoup4** | Parsing HTML untuk ekstrak gambar & teks |
| **pandas** | Manipulasi data tabular untuk tabel & export CSV |
| **plotly** | Grafik interaktif di halaman statistik |
| **sqlite3** | Database lokal (sudah bawaan Python, tidak perlu install) |

---

## 📡 Sumber Berita

| Sumber | Format |
|--------|--------|
| Antara News | RSS Feed |
| Detik | RSS Feed |
| Republika | RSS Feed |
| Liputan6 | RSS Feed |
| Tempo | RSS Feed |
| Kompas | RSS Feed |

---

## 📝 Catatan untuk Pengembangan Lanjutan

- Tambah sumber berita baru: cukup tambahkan entry di `config.py → SUMBER`
- Tambah kategori baru: tambahkan di `config.py → KATEGORI` beserta daftar kata kuncinya
- Ubah warna tema: edit `config.py → TEMA`
- Jadwal otomatis: tambahkan `schedule` library untuk scraping tiap X menit

---

*Proyek ini dibuat sebagai tugas akhir mata pelajaran Informatika SMA.*  
*Dibuat dengan Python 🐍 + Streamlit 🎈*
