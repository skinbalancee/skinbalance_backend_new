# SkinBalance Chatbot API

Chatbot **generatif + agentic** untuk aplikasi SkinBalance. Aplikasi mengirim hasil scan wajah (label dan skor) bersama
pertanyaan pengguna; chatbot menjawab berdasarkan dataset 13 sumber yang sudah dikurasi.

```
Aplikasi SkinBalance --(HTTPS, JSON)--> /chat --> Agen (LLM) --> alat-alat --> dataset (Sastrawi + TF-IDF)
        |                                              |
   hasil scan (label+skor, TANPA foto)          sesi pengguna (profil, scan, riwayat)
```

## Cara kerja singkat
1. Aplikasi memanggil `POST /chat` dengan `message` dan (opsional) `scan`.
2. Kode menentukan topik, anjuran/pantangan, masalah kulit, dan pertanyaan lanjutan (`app/pengetahuan.py`).
3. Data diambil dari `pola_tidur.csv`, `pola_makan.csv`, `panduan_perawatan.csv`, `bahan_aktif.csv`, `produk.csv`.
4. LLM merapikan bahasa jawaban. Bila LLM tidak tersedia, jawaban langsung disusun dari data.
5. Jawaban tidak memuat referensi; `sources` dan `tools_used` selalu kosong (dipertahankan agar format API tidak berubah).
   Kolom `sumber` dan `url` di CSV hanya untuk pengecekan internal.

Jangan menyimpan ulang CSV dari Excel dengan pemisah titik koma; file akan rusak.

## Menjalankan di VS Code
Butuh Python 3.9 atau lebih baru.

```bash
# 1. buat dan aktifkan virtual environment
python -m venv .venv
.venv\Scripts\activate            # Windows
source .venv/bin/activate         # macOS/Linux

# 2. install
pip install -r requirements-dev.txt

# 3. pengaturan
copy .env.example .env            # Windows   (macOS/Linux: cp .env.example .env)
# lalu isi GEMINI_API_KEY atau ANTHROPIC_API_KEY di .env

# 4. dataset lengkap (scraping 13 artikel). Lewati bila sudah punya dataset_skinbalance.json dari notebook Colab:
#    cukup salin file itu ke folder data/
python scripts/scrape_dataset.py

# 5. tes
pytest -q

# 6. coba lewat terminal
python cli.py --scan scan_contoh.json

# 7. jalankan API
uvicorn app.main:app --reload
```
Buka http://127.0.0.1:8000/docs untuk mencoba endpoint dari browser.

Tanpa langkah 4, chatbot memakai **ringkasan pendek** per sumber. Jalankan scraping dan periksa isinya
(`data/dataset_skinbalance.csv`) agar jawabannya lebih lengkap.

## Endpoint
| Endpoint | Fungsi |
|---|---|
| `POST /chat` | Kirim pertanyaan (+ hasil scan). Header `X-API-Key` wajib bila `APP_API_KEY` diisi |
| `POST /scan/ringkasan` | Panggil tepat setelah scan; chatbot langsung menjelaskan hasilnya |
| `DELETE /sesi/{id}` | Hapus profil, scan, dan riwayat sesi (logout / permintaan hapus data) |
| `GET /health` | Status, mode dataset, dan status LLM |

Contoh permintaan:
```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" -H "X-API-Key: <APP_API_KEY>" \
  -d '{"message": "Kenapa wajahku muncul flek hitam?",
       "scan": {"jenis_kulit": "berminyak",
                "masalah": [{"label": "dark_spots", "skor": 0.62}, {"label": "acne", "skor": 0.87}]}}'
```
Contoh respons (dipersingkat):
```json
{"session_id": "9f3c...", "answer": "Hasil scanmu menunjukkan kemungkinan flek hitam ... [S11]",
 "sources": [{"id": 11, "sumber": "MSD Manual Indonesia", "judul": "Melasma", "url": "https://...", "penulis_tanggal": "..."}],
 "tools_used": ["lihat_hasil_scan", "jelaskan_masalah"], "needs_doctor": false, "mode": "agen",
 "disclaimer": "Informasi umum, bukan diagnosis dan bukan pengganti konsultasi dokter."}
```
Simpan `session_id` di aplikasi dan kirim lagi di pesan berikutnya agar chatbot ingat profil, scan, dan riwayat.

## Menyesuaikan dengan model scan Anda
Edit `PETA_LABEL` di `app/scan_mapping.py`: daftar nama label model Anda dan topik dataset yang sesuai.
Label yang tidak terdaftar (mis. kerutan, kemerahan) dijawab chatbot sebagai "belum ada di sumber saya".

## Sebelum dipakai pengguna sungguhan
- **Privasi:** kirim hanya label dan skor, jangan foto wajah. Minta persetujuan pengguna, jelaskan datanya dikirim ke
  penyedia LLM, dan tinjau kepatuhan terhadap UU Pelindungan Data Pribadi (UU No. 27 Tahun 2022) bersama tim hukum.
- **Rahasia:** key LLM hanya di server (`.env`), tidak pernah di aplikasi. Jangan commit `.env`. Pakai HTTPS di server.
- **Sesi dan pembatas** tersimpan di memori satu proses. Untuk beberapa server, pindahkan ke Redis (`app/sessions.py`).
- **Isi jawaban:** beberapa sumber tidak ditinjau dokter (lihat `penulis_tanggal`). Minta dokter kulit meninjau
  jawaban untuk topik yang berisiko (retinol, kehamilan, gejala berat) dan tetap tampilkan disclaimer di aplikasi.
- **Biaya:** satu pesan memanggil LLM beberapa kali (satu per langkah agen). Atur `MAX_STEPS`, `RATE_LIMIT_PER_MIN`,
  dan pilih model yang murah.
- **Nama model** penyedia LLM sering berganti; bila muncul error 404, perbarui `LLM_MODEL` di `.env`.

## Struktur
```
app/        main.py (API), agent.py (agen), tools.py (alat), retriever.py (Sastrawi + TF-IDF),
            scan_mapping.py, llm.py, sessions.py, dataset.py, schemas.py, config.py
data/       sources.json, fallback.json, (dataset_skinbalance.json hasil scraping)
scripts/    scrape_dataset.py
tests/      pytest dengan LLM tiruan (tanpa internet dan tanpa API key)
cli.py      coba chatbot lewat terminal
```
