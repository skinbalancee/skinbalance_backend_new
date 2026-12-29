# SkinBalance Backend

## Anggota Kelompok

| No | Nama | NIM |
|----|------|-----|
| 1 | Siti Triyanah | 24090098 |
| 2 | Happy Citra Lestarii | 24090103 |
| 3 | Maulidya Aulia | 24090126 |
| 4 | Alfian Faros A | 24090135 |

REST API untuk aplikasi mobile **SkinBalance** (Flutter): akun pengguna, riwayat scan wajah, rekomendasi produk
skincare, bahan aktif, pengingat, catatan tidur/makan/air, dan chatbot.

Dibuat dari kebutuhan aplikasi Flutter (`revisi_flutter-main`): data yang tadinya disimpan di memori
(`AppSession`, katalog `skic_catalog.dart`, `skin_knowledge.dart`) sekarang disimpan di PostgreSQL dan diakses lewat API.

**Stack:** NestJS 12 · TypeScript · TypeORM · PostgreSQL 16 · JWT · class-validator

## Status model

| Bagian | Status sekarang | Cara menyambungkan model |
|---|---|---|
| Analisis kulit dari foto (scan) | **Hasil contoh (mock)**, sama seperti contoh di aplikasi | Isi `ML_SCAN_URL` di `.env` (kontrak di `docs/API.md`) |
| Rekomendasi produk | **Berbasis aturan**, port dari `recommendLocal()` di aplikasi | Ganti isi `RecommendationsService.recommend()` |
| Bahan aktif | **Berbasis tabel** (14 bahan, aturan per masalah/jenis kulit) | Ganti isi `IngredientsService.recommend()` |
| Chatbot | **Berbasis aturan**, port dari `_reply()` di aplikasi | Ganti `ChatbotService.reply()` |

Setiap hasil scan menyimpan kolom `analyzer` (`mock` atau `ml`) supaya jelas mana hasil contoh dan mana hasil model.

## Menjalankan (Windows / PowerShell)

Butuh: Node.js 22.22+ atau 24, Docker Desktop.

```powershell
# 1. Install
npm install

# 2. Siapkan konfigurasi
copy .env.example .env
#    buka .env, ganti JWT_SECRET dengan teks acak yang panjang

# 3. Nyalakan database (Docker Desktop harus sudah running). Port laptop: 5433
docker compose up -d

# 4. Jalankan server (tabel dan data awal dibuat otomatis saat NODE_ENV=development)
npm run start:dev
```

Server jalan di `http://localhost:3000`. Cek: buka alamat itu di browser, harus muncul `"status":"ok"`.
Saat pertama jalan, log menampilkan `Seed: 14 bahan aktif ...` dan `Seed: 69 produk katalog`.

Nama container (`skinbalance_postgres_container`) dan port (`5433`) sengaja berbeda dari proyek Task Management,
jadi keduanya bisa menyala bersamaan.

### Mode produksi (memakai migrasi, bukan synchronize)

```powershell
# di .env: NODE_ENV=production
npm run migration:run
npm run build
npm run start:prod
```

## Menguji

```powershell
npm test                    # 19 unit test (logika rekomendasi, bahan aktif, chatbot, compare)
node test/smoke.mjs         # 88 pengecekan ke seluruh endpoint (server harus hidup)
```

Atau impor `postman/skinbalance.postman_collection.json` ke Postman (44 request, 96 assertion), lalu
jalankan folder berurutan lewat **Runner**. Variabel `token`, `scanId`, dan lainnya terisi otomatis.

## Struktur

```
src/
  auth/            register, login (JWT)
  users/           profil (nama, email, usia, jenis kelamin)
  scans/           upload foto, analisis, riwayat, compare, foto (privat)
  products/        katalog 69 produk + pencarian/filter
  recommendations/ rekomendasi produk
  ingredients/     bahan aktif + aturan target
  reminders/       4 pengingat bawaan per user
  sleep/ diet/ water/   catatan harian
  chatbot/         chatbot berbasis aturan
  knowledge/       logika murni (tanpa database) hasil port dari aplikasi Flutter, mudah diuji
  database/        seed data awal + migrasi
docs/
  API.md           daftar endpoint, kontrak model scan, panduan sambung ke Flutter
  ERD.md           diagram relasi tabel
postman/           koleksi Postman
test/smoke.mjs     uji asap seluruh API
```

## Keamanan (yang sudah dan belum)

Sudah: kata sandi di-hash (bcrypt), JWT, semua endpoint butuh token kecuali login/register/health, data selalu
dibatasi ke pemiliknya (user lain mendapat 404), validasi ketat (field tak dikenal ditolak), foto scan **tidak**
dilayani sebagai file publik (hanya lewat `GET /scans/:id/image` dengan token), isi file foto dicek dari byte
pertamanya, `.env` dan folder `uploads/` masuk `.gitignore`.

Belum (perlu sebelum dipakai publik): pembatasan laju request (rate limit), login Google sungguhan (di aplikasi
saat ini hanya pemilih akun tiruan), reset kata sandi, HTTPS (pasang di depan, mis. reverse proxy), dan
penyimpanan foto di luar disk server bila aplikasi dijalankan di banyak server.

## Chatbot AI (chatbot-service)
`POST /chatbot` meneruskan pertanyaan + scan terakhir ke layanan Python di `chatbot-service/`.
Bila `CHATBOT_URL` kosong atau layanan mati, backend memakai jawaban berbasis aturan.

```
cd chatbot-service
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # isi GEMINI_API_KEY dan APP_API_KEY
python -m uvicorn app.main:app --host 127.0.0.1 --port 8002
```
Lalu di `.env` backend: `CHATBOT_URL=http://127.0.0.1:8002` dan `CHATBOT_API_KEY` (sama dengan `APP_API_KEY`).
