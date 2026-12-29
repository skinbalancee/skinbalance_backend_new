"""
Layanan model SkinBalance: jenis kulit + masalah kulit.

Backend NestJS memanggil: POST /predict  (multipart, field "image")
Balasan: {"skin_type": "Berminyak", "problems": ["Berjerawat"], "confidence": 0.93, ...}

Praproses HARUS sama dengan saat training (lihat notebook), semuanya ada di skin_layers.process_image:
- jenis kulit  : model A (RGB 3 channel), crop pipi
- masalah kulit: model B (RGB + peta melanin + peta hemoglobin = 5 channel), TANPA crop
Keduanya dibagi 255 sebelum masuk model.
"""
import os
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import cv2
import numpy as np
import tensorflow as tf
from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile

import skin_layers as sl

BASE = Path(__file__).parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE / "models" / "cnn_dasar_A.keras"))
CLASSES_PATH = Path(os.getenv("CLASSES_PATH", BASE / "models" / "class_names.csv"))
CROP_PATH = Path(os.getenv("CROP_PATH", BASE / "models" / "crop_pipi.txt"))
TOKEN = os.getenv("ML_SCAN_TOKEN", "")          # kosong = tanpa token
MAX_BYTES = int(os.getenv("MAX_UPLOAD_MB", "8")) * 1024 * 1024
MIN_CONFIDENCE = float(os.getenv("MIN_CONFIDENCE", "0.60"))

# Deteksi wajah agar benda non-wajah (lampu, tembok, dll.) langsung ditolak
FACE_CASCADE = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
MIN_SKIN_AREA_RATIO = float(os.getenv("MIN_SKIN_AREA_RATIO", "0.05"))


def has_face(image_bytes: bytes) -> bool:
    """Mengembalikan True jika ditemukan minimal satu wajah pada gambar."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return False
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    faces = FACE_CASCADE.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(80, 80),
    )
    return len(faces) > 0


# Model masalah kulit (opsional: bila file tidak ada, "problems" dikembalikan kosong)
MASALAH_MODEL_PATH = Path(os.getenv("MASALAH_MODEL_PATH", BASE / "models" / "mobilenet_B_masalah.keras"))
MASALAH_CLASSES_PATH = Path(os.getenv("MASALAH_CLASSES_PATH", BASE / "models" / "class_names_masalah.csv"))
# Model masalah kulit memilih 1 kelas (softmax). Kelas lain ikut dilaporkan bila peluangnya >= ambang ini.
PROBLEM_THRESHOLD = float(os.getenv("PROBLEM_THRESHOLD", "0.25"))
MAX_PROBLEMS = int(os.getenv("MAX_PROBLEMS", "3"))

KELAS = [l.strip() for l in CLASSES_PATH.read_text().splitlines() if l.strip()]
CROP_PIPI = CROP_PATH.read_text().strip().lower() == "true"
MODEL = tf.keras.models.load_model(MODEL_PATH, safe_mode=True, compile=False)
assert MODEL.output_shape[-1] == len(KELAS), (
    f"Model punya {MODEL.output_shape[-1]} kelas, tapi class_names.csv berisi {len(KELAS)}")
assert MODEL.input_shape[1:3] == (sl.IMG_SIZE, sl.IMG_SIZE)

MASALAH_MODEL = None
KELAS_MASALAH: list[str] = []
if MASALAH_MODEL_PATH.exists() and MASALAH_CLASSES_PATH.exists():
    KELAS_MASALAH = [l.strip() for l in MASALAH_CLASSES_PATH.read_text().splitlines() if l.strip()]
    MASALAH_MODEL = tf.keras.models.load_model(MASALAH_MODEL_PATH, safe_mode=True, compile=False)
    assert MASALAH_MODEL.output_shape[-1] == len(KELAS_MASALAH), (
        f"Model masalah punya {MASALAH_MODEL.output_shape[-1]} kelas, "
        f"tapi class_names_masalah.csv berisi {len(KELAS_MASALAH)}")
    MASALAH_IMG_SIZE = int(MASALAH_MODEL.input_shape[1])
    print(f"[ml] Urutan kelas masalah kulit yang dipakai: {KELAS_MASALAH}\n"
          f"[ml] PASTIKAN sama dengan class_names.csv hasil export training masalah kulitmu.")


def label_masalah(key: str) -> str:
    """Kunci folder dataset -> label yang dikenal backend/app, mis. pori_besar -> 'Pori besar', jerawat -> 'Berjerawat'."""
    k = key.replace("_", " ").strip().lower()
    if k == "jerawat":
        return "Berjerawat"
    return k[:1].upper() + k[1:]


app = FastAPI(title="SkinBalance ML", version="1.2")


def cek_token(authorization: str | None = Header(default=None)):
    if TOKEN and authorization != f"Bearer {TOKEN}":
        raise HTTPException(status_code=401, detail="Token tidak valid")


@app.get("/health")
def health():
    return {"status": "ok", "kelas": KELAS, "crop_pipi": CROP_PIPI,
            "model_masalah_aktif": MASALAH_MODEL is not None, "kelas_masalah": KELAS_MASALAH}


@app.post("/predict", dependencies=[Depends(cek_token)])
async def predict(image: UploadFile = File(...)):
    data = await image.read()
    if not data or len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Ukuran foto tidak valid")

    # 1. Tolak langsung jika tidak ada wajah terdeteksi
    if not has_face(data):
        raise HTTPException(
            status_code=422,
            detail="Wajah tidak terdeteksi.",
        )

    o = sl.process_image(data, crop=CROP_PIPI)
    if o is None:
        raise HTTPException(status_code=422, detail="Gambar tidak bisa dibaca")

    kulit = float((o["mask"] > 0).mean())
    if kulit < MIN_SKIN_AREA_RATIO:
        raise HTTPException(
            status_code=422,
            detail="Wajah tidak terdeteksi.",
        )

    x = o["rgb_u8"][None].astype("float32") / 255.0
    p = MODEL.predict(x, verbose=0)[0]
    i = int(np.argmax(p))

    problems: list[str] = []
    prob_detail: dict[str, float] = {}
    if MASALAH_MODEL is not None:
        om = sl.process_image(data, size=MASALAH_IMG_SIZE, crop=False)   # masalah kulit dinilai dari seluruh wajah, tanpa crop pipi
        x5 = np.concatenate([om["rgb_u8"], om["mel_u8"][..., None], om["hem_u8"][..., None]],
                            axis=-1)[None].astype("float32") / 255.0
        pm = MASALAH_MODEL.predict(x5, verbose=0)[0]
        urut = [int(j) for j in np.argsort(pm)[::-1]]
        pilih = [urut[0]] + [j for j in urut[1:] if pm[j] >= PROBLEM_THRESHOLD]
        problems = [label_masalah(KELAS_MASALAH[j]) for j in pilih[:MAX_PROBLEMS]]
        prob_detail = {label_masalah(k): round(float(v), 4) for k, v in zip(KELAS_MASALAH, pm)}

    return {
        "skin_type": KELAS[i].capitalize(),
        "problems": problems,
        "confidence": round(float(p[i]), 4),
        "low_confidence": bool(p[i] < MIN_CONFIDENCE),
        "face_cropped": bool(o["cropped"]),
        "skin_area_ratio": round(kulit, 3),
        "probabilities": {k: round(float(v), 4) for k, v in zip(KELAS, p)},
        "problem_probabilities": prob_detail,
    }
