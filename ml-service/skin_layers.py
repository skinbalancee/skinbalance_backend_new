"""
skin_layers.py
Pemisahan lapisan kulit (epidermis/melanin & dermis/hemoglobin) dari FOTO BIASA
+ ekstraksi fitur citra untuk SkinBalance.

Materi Citra Digital yang dipakai:
  - Domain spasial & restorasi : denoising, CLAHE (histogram equalization adaptif)
  - Ruang warna                 : BGR -> RGB / HSV / YCrCb / Lab
  - Segmentasi                  : thresholding warna kulit (YCrCb), morfologi, connected components
  - Ekstraksi fitur             : warna (HSV/Lab), tekstur (GLCM, Laplacian), bentuk/area bintik
  - Pemisahan pigmen            : optical density (Beer-Lambert) + color deconvolution

CATATAN ILMIAH: kamera tidak menembus kulit. Fungsi di sini MEMPERKIRAKAN sebaran
melanin (epidermis) dan hemoglobin (dermis) dari warna foto, memakai sifat
penyerapan cahaya kedua pigmen. Vektor serap bersifat aproksimasi dan bisa dikalibrasi.
"""
import base64

import cv2
import numpy as np
from skimage import data as _skdata
from skimage.feature import Cascade, graycomatrix, graycoprops

IMG_SIZE = 128

# ---------------------------------------------------------------- vektor serap
# Urutan komponen = (R, G, B) pada ruang optical density.
# Melanin menyerap landai, makin kuat ke arah biru.
# Hemoglobin menyerap kuat di hijau-biru dan lemah di merah.
_MEL = np.array([0.34, 0.52, 0.78])
_HEM = np.array([0.12, 0.74, 0.66])


def _build_matrix():
    m = _MEL / np.linalg.norm(_MEL)
    h = _HEM / np.linalg.norm(_HEM)
    r = np.cross(m, h)  # komponen ke-3 = residu (bayangan/pencahayaan)
    r = r / np.linalg.norm(r)
    return np.stack([m, h, r])


_M = _build_matrix()
_MINV = np.linalg.inv(_M)
REL_LO, REL_HI = 0.2, 0.6  # peta relatif: -0.2 -> 0, baseline kulit -> ~64, +0.6 -> 255

FEATURE_NAMES_RGB = [
    "H_mean", "S_mean", "V_mean", "S_std", "V_std",
    "Lab_a_mean", "Lab_b_mean",
    "gray_std", "laplacian_var", "highlight_ratio",
    "glcm_contrast", "glcm_homogeneity", "glcm_energy", "glcm_correlation",
]
FEATURE_NAMES_LAYER = [
    "mel_mean", "mel_std", "mel_contrast", "mel_spot_count", "mel_spot_ratio",
    "hem_mean", "hem_std", "hem_contrast", "hem_spot_count", "hem_spot_ratio",
]


# ---------------------------------------------------------------- baca & praproses
def read_image(src):
    """Baca gambar dari path (aman untuk nama file Unicode) atau bytes."""
    if isinstance(src, (bytes, bytearray)):
        data = np.frombuffer(src, np.uint8)
    else:
        data = np.fromfile(src, np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)  # BGR atau None


STD_SIDE = 512
_DET = None


def standardize_source(bgr, side=STD_SIDE, quality=85):
    """
    Samakan resolusi & kompresi semua foto (sisi terpanjang = 512 px, JPEG kualitas 85).
    Dataset dari banyak sumber punya resolusi/kompresi berbeda-beda; itu bisa jadi
    'petunjuk' yang dipelajari model padahal bukan kondisi kulit.
    """
    h, w = bgr.shape[:2]
    s = side / max(h, w)
    interp = cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC
    bgr = cv2.resize(bgr, (max(1, round(w * s)), max(1, round(h * s))), interpolation=interp)
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)


def crop_pipi(bgr):
    """
    Deteksi wajah (LBP cascade) lalu ambil area pipi. Foto yang wajahnya tidak
    terdeteksi (umumnya sudah close-up) dikembalikan apa adanya.
    Return (gambar, apakah_wajah_ditemukan).
    """
    global _DET
    if _DET is None:
        _DET = Cascade(_skdata.lbp_frontal_face_cascade_filename())
    h, w = bgr.shape[:2]
    sc = min(1.0, 480.0 / max(h, w))
    small = cv2.resize(bgr, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA) if sc < 1 else bgr
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    f = _DET.detect_multi_scale(img=g, scale_factor=1.2, step_ratio=1,
                                min_size=(48, 48), max_size=(g.shape[1], g.shape[0]))
    if len(f) == 0:
        return bgr, False
    b = max(f, key=lambda d: d["width"])
    x, y, fw, fh = [int(v / sc) for v in (b["c"], b["r"], b["width"], b["height"])]
    H, W = bgr.shape[:2]
    # dua kandidat pipi (kiri & kanan wajah); pilih yang paling banyak berisi kulit
    # (menghindari mata, alis, rambut, bayangan)
    cands = []
    for x0, x1 in ((0.04, 0.44), (0.56, 0.96)):
        c = bgr[max(0, y + int(fh * .48)): min(H, y + int(fh * .88)),
                max(0, x + int(fw * x0)): min(W, x + int(fw * x1))]
        if c.size and min(c.shape[:2]) >= 24:
            cands.append((float((skin_mask(c) > 0).mean()), c))
    if not cands:
        return bgr, False
    return max(cands, key=lambda t: t[0])[1], True


def random_degrade(bgr, rng=None):
    """Augmentasi pelepas petunjuk sumber foto: turun-naik resolusi, blur, noise,
    variasi cahaya ringan, dan kompresi JPEG acak (hanya untuk data latih)."""
    rng = rng if rng is not None else np.random
    h, w = bgr.shape[:2]
    s = rng.uniform(0.4, 1.0)
    if s < 0.95:
        bgr = cv2.resize(cv2.resize(bgr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA),
                         (w, h), interpolation=cv2.INTER_LINEAR)
    if rng.rand() < 0.5:
        k = int(rng.choice([3, 5]))
        bgr = cv2.GaussianBlur(bgr, (k, k), 0)
    if rng.rand() < 0.5:
        bgr = np.clip(bgr.astype(np.float32) + rng.normal(0, rng.uniform(2, 8), bgr.shape), 0, 255).astype(np.uint8)
    bgr = np.clip(bgr.astype(np.float32) * rng.uniform(0.9, 1.1) + rng.uniform(-12, 12), 0, 255).astype(np.uint8)
    q = int(rng.uniform(35, 90))
    return cv2.imdecode(cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR)


def preprocess(bgr, size=IMG_SIZE):
    """Crop tengah jadi persegi, resize, lalu denoising (restorasi citra)."""
    h, w = bgr.shape[:2]
    s = min(h, w)
    y0, x0 = (h - s) // 2, (w - s) // 2
    bgr = bgr[y0:y0 + s, x0:x0 + s]
    bgr = cv2.resize(bgr, (size, size), interpolation=cv2.INTER_AREA)
    return cv2.fastNlMeansDenoisingColored(bgr, None, 5, 5, 7, 15)


def equalize_gray(bgr):
    """CLAHE pada kanal L (Lab) -> gray uint8 untuk fitur tekstur."""
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    return clahe.apply(lab[..., 0])


# ---------------------------------------------------------------- segmentasi kulit
def skin_mask(bgr):
    """Segmentasi area kulit: thresholding YCrCb + buang piksel sangat gelap (border hitam,
    rambut, bayangan) + morfologi."""
    ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb)
    mask = cv2.inRange(ycrcb, (0, 133, 77), (255, 180, 135))
    not_dark = (bgr.max(axis=2) >= 35).astype(np.uint8) * 255
    mask = cv2.bitwise_and(mask, not_dark)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    if (mask > 0).mean() < 0.15:  # fallback: semua piksel yang tidak gelap
        mask = not_dark if (not_dark > 0).mean() >= 0.15 else np.full(mask.shape, 255, np.uint8)
    return mask


# ---------------------------------------------------------------- pemisahan lapisan
def separate_layers(bgr):
    """
    Optical density + color deconvolution.
    Return (melanin, hemoglobin) dalam satuan OD (float, boleh negatif).
      melanin     -> lapisan luar (epidermis): flek, bekas jerawat
      hemoglobin  -> lapisan dalam (dermis)  : kemerahan, jerawat aktif, iritasi
    """
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    od = -np.log((rgb + 1.0) / 256.0)                 # Beer-Lambert
    c = od.reshape(-1, 3) @ _MINV.astype(np.float32)   # od = c @ M  ->  c = od @ M^-1
    c = c.reshape(rgb.shape)
    return c[..., 0], c[..., 1]


def to_u8_rel(layer, mask):
    """
    Peta RELATIF terhadap kulit dasar orang itu (median area kulit dikurangkan).
    Ini membuang pengaruh warna kulit dasar, pencahayaan, dan white balance,
    sehingga yang tampak hanya bagian yang lebih pekat/merah dari kulit sekitarnya.
    Di luar area kulit nilainya 0.
    """
    m = mask > 0
    med = float(np.median(layer[m])) if m.sum() > 10 else 0.0
    u8 = np.clip((layer - med + REL_LO) / (REL_LO + REL_HI) * 255.0, 0, 255)
    u8[~m] = 0
    return u8.astype(np.uint8)


def _layer_stats(layer, mask):
    """mean, std, kontras lokal, jumlah bintik, rasio luas bintik."""
    vals = layer[mask > 0]
    if vals.size < 10:
        return [0.0, 0.0, 0.0, 0.0, 0.0]
    med, std = float(np.median(vals)), float(vals.std())
    contrast = float(np.percentile(vals, 95) - med)
    binm = ((layer > med + 2.0 * std) & (mask > 0)).astype(np.uint8)
    binm = cv2.morphologyEx(binm, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(binm)
    areas = stats[1:, cv2.CC_STAT_AREA]
    areas = areas[areas >= 4]
    ratio = float(areas.sum()) / max(1, int((mask > 0).sum()))
    return [float(vals.mean()), std, contrast, float(len(areas)), ratio]


# ---------------------------------------------------------------- fitur
def features_rgb(bgr, gray_eq, mask):
    """Fitur warna (HSV, Lab) + tekstur (GLCM, Laplacian) + kilap (minyak)."""
    m = mask > 0
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    H, S, V = hsv[..., 0][m], hsv[..., 1][m], hsv[..., 2][m]
    highlight = float(((V >= 220) & (S <= 70)).mean())

    g32 = (gray_eq // 8).astype(np.uint8)  # 32 level
    glcm = graycomatrix(g32, distances=[1], angles=[0, np.pi / 2],
                        levels=32, symmetric=True, normed=True)
    props = [float(graycoprops(glcm, p).mean())
             for p in ("contrast", "homogeneity", "energy", "correlation")]
    lap = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return [
        float(H.mean()), float(S.mean()), float(V.mean()), float(S.std()), float(V.std()),
        float(lab[..., 1][m].mean()), float(lab[..., 2][m].mean()),
        float(gray[m].std()), lap, highlight, *props,
    ]


def features_layers(mel, hem, mask):
    return _layer_stats(mel, mask) + _layer_stats(hem, mask)


# ---------------------------------------------------------------- pipeline utama
def process_image(src, size=IMG_SIZE, crop=False, augment=False, rng=None):
    """
    Satu foto -> semua yang dibutuhkan model.
      crop=True    : ambil area pipi bila wajah terdeteksi (dipakai untuk model JENIS kulit)
      augment=True : degradasi acak, hanya untuk membuat salinan data latih
    Pipeline yang sama WAJIB dipakai saat training dan saat uji/backend.
    Return dict, atau None kalau file tidak terbaca.
      rgb_u8  (H,W,3) RGB  -> input Model A
      mel_u8, hem_u8 (H,W) -> peta lapisan; Model B = rgb + mel + hem (5 channel)
      feat_rgb / feat_layer -> fitur untuk KNN/SVM/PCA/LDA
      cropped              -> True bila area pipi berhasil di-crop
    """
    raw = read_image(src)
    if raw is None:
        return None
    raw = standardize_source(raw)
    cropped = False
    if crop:
        raw, cropped = crop_pipi(raw)
    if augment:
        raw = random_degrade(raw, rng)
    bgr = preprocess(raw, size)
    mask = skin_mask(bgr)
    gray_eq = equalize_gray(bgr)
    mel, hem = separate_layers(bgr)
    return {
        "rgb_u8": cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB),
        "mask": mask,
        "mel_u8": to_u8_rel(mel, mask),
        "hem_u8": to_u8_rel(hem, mask),
        "feat_rgb": np.array(features_rgb(bgr, gray_eq, mask), np.float32),
        "feat_layer": np.array(features_layers(mel, hem, mask), np.float32),
        "cropped": cropped,
    }


# ---------------------------------------------------------------- untuk backend / Flutter
def _png_b64(img_bgr):
    ok, buf = cv2.imencode(".png", img_bgr)
    return base64.b64encode(buf.tobytes()).decode("ascii")


def analyze_for_app(src, size=IMG_SIZE, crop=False):
    """
    Dipakai endpoint backend (FastAPI/Flask): kirim peta lapisan sebagai PNG base64
    untuk tab "Lapisan Kulit" di aplikasi Flutter.
    """
    out = process_image(src, size, crop=crop)
    if out is None:
        return None
    mel_c = cv2.applyColorMap(out["mel_u8"], cv2.COLORMAP_INFERNO)  # epidermis
    hem_c = cv2.applyColorMap(out["hem_u8"], cv2.COLORMAP_HOT)      # dermis
    orig = cv2.cvtColor(out["rgb_u8"], cv2.COLOR_RGB2BGR)
    f = dict(zip(FEATURE_NAMES_LAYER, out["feat_layer"].tolist()))
    return {
        "original_png": _png_b64(orig),
        "epidermis_melanin_png": _png_b64(mel_c),
        "dermis_hemoglobin_png": _png_b64(hem_c),
        "dark_spot_count": int(f["mel_spot_count"]),
        "redness_spot_count": int(f["hem_spot_count"]),
        "dark_spot_area_ratio": round(f["mel_spot_ratio"], 4),
        "redness_area_ratio": round(f["hem_spot_ratio"], 4),
    }