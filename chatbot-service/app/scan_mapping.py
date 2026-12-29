from __future__ import annotations

import re
from typing import Optional

# Label hasil scan (Inggris/Indonesia) -> topik di dataset.
# Label yang tidak ada di sini (mis. redness, dark circles) dianggap TIDAK tercakup.
# Sesuaikan daftar ini dengan label yang benar-benar dikeluarkan model scan Anda.
PETA_LABEL = {
    "jerawat": "Jerawat", "acne": "Jerawat", "acne vulgaris": "Jerawat", "pimple": "Jerawat", "pimples": "Jerawat",
    "bekas jerawat": "Bekas jerawat", "bopeng": "Bekas jerawat", "acne scar": "Bekas jerawat",
    "acne scars": "Bekas jerawat", "scar": "Bekas jerawat", "scars": "Bekas jerawat",
    "post acne": "Bekas jerawat", "pih": "Bekas jerawat", "pie": "Bekas jerawat",
    "flek hitam": "Flek hitam", "flek": "Flek hitam", "melasma": "Flek hitam", "dark spot": "Flek hitam",
    "dark spots": "Flek hitam", "pigmentation": "Flek hitam", "hyperpigmentation": "Flek hitam",
    "age spot": "Flek hitam", "age spots": "Flek hitam", "freckles": "Flek hitam",
    "pori besar": "Pori besar", "pori": "Pori besar", "pore": "Pori besar", "pores": "Pori besar",
    "large pores": "Pori besar", "enlarged pores": "Pori besar",
    "dehidrasi": "Dehidrasi", "dehydration": "Dehidrasi", "dehydrated": "Dehidrasi",
    "kering": "Jenis kulit", "dry": "Jenis kulit", "dry skin": "Jenis kulit", "dryness": "Dehidrasi",
    "iritasi": "Iritasi", "irritation": "Iritasi", "irritated": "Iritasi",
    "penuaan": "Penuaan", "penuaan dini": "Penuaan", "aging": "Penuaan", "kerutan": "Penuaan",
    "keriput": "Penuaan", "wrinkle": "Penuaan", "wrinkles": "Penuaan",
    "berminyak": "Jenis kulit", "oily": "Jenis kulit", "kombinasi": "Jenis kulit", "combination": "Jenis kulit",
    "normal": "Jenis kulit", "sensitif": "Jenis kulit", "sensitive": "Jenis kulit",
}
_KUNCI_PANJANG_DULU = sorted(PETA_LABEL, key=len, reverse=True)


def normalisasi(label: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[_\-]+", " ", label.lower())).strip()


def petakan(label: str) -> Optional[str]:
    n = normalisasi(label)
    if n in PETA_LABEL:
        return PETA_LABEL[n]
    for kunci in _KUNCI_PANJANG_DULU:
        if len(kunci) >= 4 and kunci in n:
            return PETA_LABEL[kunci]
    return None


def keyakinan(skor: Optional[float]) -> str:
    if skor is None:
        return "tidak diketahui"
    if skor >= 0.75:
        return "tinggi"
    if skor >= 0.5:
        return "sedang (masih berupa kemungkinan)"
    return "rendah (perlu dikonfirmasi)"
