# ml-service: model jenis kulit + masalah kulit

Layanan kecil (Python + FastAPI) yang memuat dua model hasil training notebook-mu: `cnn_dasar_A.keras` (jenis kulit) dan `mobilenet_B_masalah.keras` (masalah kulit).
Backend NestJS memanggilnya lewat `ML_SCAN_URL`. Backend tidak membaca file model langsung.

## Isi
> Zip ini **tidak menyertakan file model** (ukurannya besar). Salin dua file `.keras` milikmu ke folder `models/` dan beri nama persis: `cnn_dasar_A.keras` dan `mobilenet_B_masalah.keras` (isinya: file yang kamu kirim, tanpa akhiran `.zip`).

- `app.py` – layanan (`GET /health`, `POST /predict`)
- `skin_layers.py` – praproses dari notebook (standarisasi foto, crop pipi, resize 128, denoising). **Jangan diubah**: harus sama persis dengan saat training.
- `models/cnn_dasar_A.keras` – modelmu (input 128×128 RGB, 4 kelas, dibagi 255)
- `models/class_names.csv` – urutan kelas: `berminyak, kering, normal, sensitif`
- `models/crop_pipi.txt` – `True` (jenis kulit dinilai dari area pipi)
- `models/mobilenet_B_masalah.keras` – model masalah kulit (input 128×128×5: foto + peta melanin + peta hemoglobin, 8 kelas, tanpa crop pipi)
- `models/class_names_masalah.csv` – urutan 8 kelas masalah. **Ini tebakan alfabet dari nama folder dataset. Samakan dengan `class_names.csv` hasil export training masalahmu.**

## Menjalankan (Python 3.10–3.13)
```
cd ml-service
python -m venv .venv
.venv\Scripts\activate          # Windows   (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8001
```
Cek: buka http://127.0.0.1:8001/health lalu pastikan ada daftar 4 kelas.

Lalu di `.env` backend isi:
```
ML_SCAN_URL=http://127.0.0.1:8001/predict
```
Restart backend (`npm run start:dev`). Respons scan akan berisi `"analyzer": "ml"`.

## Kontrak
`POST /predict` (multipart, field `image`) membalas
```json
{"skin_type":"Normal","problems":["Penuaan"],"confidence":0.77,"low_confidence":false,
 "face_cropped":true,"skin_area_ratio":1.0,"probabilities":{"berminyak":0.13,"kering":0.10,"normal":0.77,"sensitif":0.0}}
```
- `problems`: model masalah kulit memilih 1 kelas (softmax). Kelas lain ikut bila peluangnya ≥ `PROBLEM_THRESHOLD` (default 0.25), maksimal `MAX_PROBLEMS` (default 3). Foto selalu mendapat minimal satu masalah, karena modelnya tidak punya kelas "tidak ada masalah".
- `low_confidence: true` bila keyakinan tertinggi < 0.60 (hasil kurang bisa dipercaya).
- Opsional: env `ML_SCAN_TOKEN` (samakan dengan di backend), `MIN_CONFIDENCE`, `MAX_UPLOAD_MB`.

## Catatan penting
- Urutan kelas diambil dari `LabelEncoder` di notebook (alfabet). Kalau `class_names.csv` dari hasil export-mu berbeda, ganti isi file ini dengan punyamu.
- Model memuat dengan `safe_mode=True`, jadi file `.keras` yang berisi kode tersembunyi akan ditolak.
- Akurasi 90% itu dari data uji internal (120 foto). Foto dari HP pengguna bisa lebih rendah, uji dulu dengan foto sungguhan.
