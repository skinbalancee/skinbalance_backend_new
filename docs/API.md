# API SkinBalance

Base URL: `http://localhost:3000` (emulator Android: `http://10.0.2.2:3000`; HP asli: alamat IP laptop di WiFi yang sama, mis. `http://192.168.1.5:3000`).

## Format respons

Sukses:
```json
{ "success": true, "statusCode": 200, "message": "Request berhasil", "data": { } }
```
Error (semua jenis error memakai bentuk yang sama):
```json
{ "success": false, "statusCode": 400, "timestamp": "...", "path": "/scans", "method": "POST", "error": ["age must not be greater than 90"] }
```
`error` berupa teks atau daftar teks. Kode umum: `400` validasi, `401` token tidak ada/salah, `404` tidak ditemukan (termasuk data milik user lain), `409` data kembar, `502` layanan model bermasalah.

Semua endpoint **butuh header** `Authorization: Bearer <accessToken>` kecuali `GET /`, `POST /auth/register`, `POST /auth/login`.
Semua id berupa UUID.

## Endpoint dan layar aplikasi yang memakainya

| Method & path | Fungsi | Layar Flutter |
|---|---|---|
| `GET /` | Cek aplikasi hidup | Splash (opsional) |
| `POST /auth/register` `{name, email, password}` | Daftar, langsung mendapat token | `register.dart` |
| `POST /auth/login` `{email, password}` | Masuk | `login.dart` |
| `GET /users/me` | Profil | `profile_screen.dart` |
| `PATCH /users/me` `{name?, email?, age?, gender?}` | Ubah profil (usia 10-90; gender `Perempuan`/`Laki-laki`) | `profile_setup.dart`, `profile_screen.dart` |
| `POST /scans` (multipart: `image`, `age`) | Scan baru, mengembalikan hasil lengkap | `face_scan_screen.dart` → `skin_analysis_screen.dart` |
| `GET /scans?page=&limit=` | Riwayat, terbaru dulu | `history_screen.dart` |
| `GET /scans/latest` | Scan terakhir (`data` bernilai `null` bila belum pernah scan) | `home_screen.dart`, `active_ingredients_screen.dart`, chatbot |
| `GET /scans/:id` | Detail satu scan | `history_screen.dart` → `skin_analysis_screen.dart` |
| `GET /scans/:id/image` | Foto scan (butuh token, hanya pemilik) | thumbnail scan |
| `GET /scans/:id/recommendations?topK=` | Rekomendasi produk dari scan | `product_recommendation_screen.dart` |
| `GET /scans/compare?beforeId=&afterId=` | Perbandingan dua scan | `compare_screen.dart` |
| `DELETE /scans/:id` | Hapus scan dan fotonya (204). Tambahan, belum dipakai aplikasi saat ini | — |
| `GET /products?q=&type=&skinType=&concern=&ingredient=&page=&limit=` | Katalog + filter | — |
| `GET /products/:id` | Satu produk | — |
| `GET /recommendations?skinType=&problems=a,b&topK=` | Rekomendasi tanpa harus scan | `product_recommendation_screen.dart` |
| `GET /ingredients` | 14 bahan aktif (urutan sama dengan aplikasi). Bahan untuk scan terakhir sudah ada di `GET /scans/latest` | `active_ingredients_screen.dart` |
| `GET /ingredients/recommend?skinType=&problems=&age=` | Bahan aktif relevan + catatan usia | `skin_analysis_screen.dart` |
| `GET /reminders`, `PATCH /reminders/:id` `{enabled?, hour?, minute?, days?}` | Pengingat | `reminder_screen.dart` |
| `PUT /sleep-logs` `{date?, hours, quality}`, `GET /sleep-logs?days=7` | Catatan tidur + rata-rata | `sleep_pattern_screen.dart` |
| `POST /diet-logs` `{mealTime, note, date?}`, `GET /diet-logs?date=`, `DELETE /diet-logs/:id` | Catatan makan | `diet_pattern_screen.dart` |
| `GET /water?date=`, `PUT /water` `{glasses, date?}` | Air putih (0-12 gelas, 250 ml) | `diet_pattern_screen.dart`, `home_screen.dart` |
| `POST /chatbot` `{message}` | Jawaban chatbot: `{reply, needsDoctor, disclaimer, source}` (`source`: `ai` atau `rules`) | `chatbot_screen.dart` |
| `DELETE /chatbot/session` | Hapus riwayat percakapan `{deleted}` | logout |

Nilai yang diterima:
- Jenis kulit: `Berminyak`, `Kering`, `Normal`, `Sensitif` (huruf besar-kecil bebas).
- Masalah: `Flek hitam`, `Berjerawat`, `Bekas jerawat`, `Penuaan`, `Dehidrasi`, `Kusam`, `Iritasi`, `Pori besar`. Kunci model seperti `jerawat` juga diterima.
- `problems` dipisah koma: `?problems=Berjerawat,Pori besar`.
- `mealTime`: `Sarapan`, `Makan siang`, `Makan malam`, `Camilan`. `quality`: `Kurang`, `Cukup`, `Baik`.
- Tanggal: `YYYY-MM-DD`, tidak boleh di masa depan. "Hari ini" mengikuti `APP_TIMEZONE` (default `Asia/Jakarta`).

## Bentuk data penting

**Hasil scan** (`POST /scans`, `GET /scans/:id`, `GET /scans/latest`):
```json
{
  "id": "…", "date": "2026-12-16T12:00:00.000Z",
  "skinType": "Berminyak", "problems": ["Berjerawat", "Pori besar"],
  "summary": "Berminyak, Berjerawat, Pori besar",
  "age": 21, "imageUrl": "/scans/<id>/image", "analyzer": "mock",
  "skinTypeDescription": "Produksi minyak cenderung berlebih, …",
  "problemInfo": [{ "name": "Berjerawat", "description": "Ada jerawat atau komedo aktif" }],
  "ingredients": [{ "name": "Salicylic acid", "benefit": "…", "note": "…" }],
  "ageNote": "Fokus pada pembersih lembut, …"
}
```
Usia diambil dari field `age` pada request; bila kosong dipakai usia dari profil. `imageUrl` bernilai `null` bila scan tanpa foto.

**Produk** (nama field sama dengan `RecommendedProduct` di aplikasi):
```json
{ "id": "…", "produk": "somethinc 2% salicylic acid bha acne serum", "brand": "somethinc",
  "jenisProduk": "serum", "bahanAktif": "salicylic acid", "untukKulit": "berminyak",
  "masalahKulit": "jerawat", "ukuran": "20 ml", "tahunRilis": 2020,
  "imageUrl": null, "shopeeUrl": "https://shopee.co.id/search?keyword=…" }
```
`shopeeUrl` selalu terisi: link produk bila ada, kalau tidak berupa pencarian Shopee (sama seperti perilaku aplikasi).
Respons rekomendasi: `{ "items": [ …produk + "skor" ], "catatan": null | "teks" }`.

**Perbandingan scan** (`GET /scans/compare`):
```json
{ "before": { }, "after": { },
  "comparison": { "skinTypeChanged": false, "resolvedProblems": ["Berjerawat"], "newProblems": [],
                  "remainingProblems": ["Pori besar"], "problemCountBefore": 2, "problemCountAfter": 1,
                  "trend": "improved" } }
```
`trend`: `improved` (masalah berkurang), `worsened` (bertambah), `unchanged`. Ini hanya membandingkan **jumlah** masalah.

## Menyambungkan model scan wajah

Isi di `.env`:
```
ML_SCAN_URL=http://localhost:8000/analyze
ML_SCAN_TOKEN=          # opsional, dikirim sebagai Authorization: Bearer …
ML_SCAN_TIMEOUT_MS=15000
```
Backend lalu mengirim foto ke layanan model Anda:

```
POST {ML_SCAN_URL}
Content-Type: multipart/form-data
field "image": file foto (JPEG/PNG/WebP)
```
dan mengharapkan jawaban JSON:
```json
{ "skin_type": "Berminyak", "problems": ["Berjerawat", "Pori besar"] }
```
- Nama boleh label tampilan (`Berjerawat`) atau kunci model (`jerawat`). Huruf besar-kecil bebas.
- `problems` boleh kosong. Label masalah yang tidak dikenal dilewati (dicatat di log), jenis kulit yang tidak dikenal ditolak.
- Selama `ML_SCAN_URL` terisi, foto **wajib** dikirim (400 bila kosong), scan disimpan dengan `analyzer: "ml"`, dan error dari layanan model menjadi `502` (tidak diam-diam jatuh ke hasil contoh).
- Kosongkan `ML_SCAN_URL` untuk kembali ke hasil contoh (`analyzer: "mock"`).

Kodenya: `src/scans/skin-analyzer.service.ts`. Bila kontrak model Anda berbeda (nama field, format), ubah fungsi `callModel()` di file itu saja.

Untuk **rekomendasi** dan **bahan aktif**, titik penggantian modelnya adalah `RecommendationsService.recommend()` dan `IngredientsService.recommend()`. Selama bentuk keluarannya sama, aplikasi tidak perlu diubah.

## Menyambungkan dari Flutter

Belum diuji di perangkat (tidak ada Flutter di lingkungan pembuatan). Contoh pola pemakaian dengan paket `http`:

```dart
// pubspec.yaml: http: ^1.2.0
const baseUrl = 'http://10.0.2.2:3000'; // emulator Android; HP asli pakai IP laptop

Future<Map<String, dynamic>> login(String email, String password) async {
  final res = await http.post(Uri.parse('$baseUrl/auth/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email, 'password': password}));
  final json = jsonDecode(res.body);
  if (json['success'] != true) throw Exception(json['error'].toString());
  return json['data']; // {user, accessToken, tokenType}
}

Future<Map<String, dynamic>> uploadScan(String token, String? imagePath, int? age) async {
  final req = http.MultipartRequest('POST', Uri.parse('$baseUrl/scans'))
    ..headers['Authorization'] = 'Bearer $token';
  if (age != null) req.fields['age'] = '$age';
  if (imagePath != null) req.files.add(await http.MultipartFile.fromPath('image', imagePath));
  final res = await http.Response.fromStream(await req.send());
  return jsonDecode(res.body)['data'];
}

// Foto scan butuh token:
Image.network('$baseUrl${scan['imageUrl']}', headers: {'Authorization': 'Bearer $token'});
```
Catatan: koneksi `http://` (bukan HTTPS) di Android rilis butuh izin `INTERNET` dan `android:usesCleartextTraffic="true"` di `AndroidManifest.xml`; simpan token dengan `flutter_secure_storage`.
Dua hal di aplikasi saat ini yang belum punya padanan di backend: tombol **login Google** (masih pemilih akun tiruan) dan konten statis **panduan perawatan / tips gaya hidup** (tetap di aplikasi).
