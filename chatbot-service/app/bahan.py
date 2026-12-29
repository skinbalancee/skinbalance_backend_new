"""Rekomendasi bahan aktif dari data CELESTIA (frekuensi kemunculan, tanpa model ML)."""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import List, Optional

from . import db

BERKAS = Path(__file__).resolve().parent.parent / "data" / "bahan_aktif.csv"

# Kode mengikuti SKIN_KODE dan CONCERN_KODE di notebook training.
# "kombinasi" tidak ada di data: didekati dengan gabungan normal (0) dan berminyak (2).
SKIN_KODE = {"normal": {"0"}, "kering": {"1"}, "berminyak": {"2"}, "sensitif": {"3"}, "kombinasi": {"0", "2"}}
CONCERN_KODE = {"bekas jerawat": "0", "dehidrasi": "1", "flek hitam": "2", "iritasi": "3",
                "jerawat": "4", "kusam": "5", "penuaan": "6", "pori besar": "7"}
RETINOID = ("retinol", "retinal", "retinoid", "retinyl", "tretinoin", "adapalene")


def muat_baris() -> List[dict]:
    return db.baris(BERKAS.name, BERKAS.parent)


def kelompok_umur(umur: int) -> str:
    for batas, nama in ((18, "14-18"), (24, "19-24"), (36, "25-36"), (45, "37-45")):
        if umur <= batas:
            return nama
    return "45+"


def cari_bahan(jenis_kulit: str, masalah: str, umur: Optional[int] = None,
               hamil: bool = False, n: int = 3) -> List[str]:
    kode = CONCERN_KODE.get(masalah.lower())
    if kode is None:
        return []
    baris = [b for b in muat_baris() if b["concern"] == kode]
    jenis = SKIN_KODE.get((jenis_kulit or "").strip().lower())
    # Persempit bertahap; bila hasilnya kosong, saringan itu dilewati.
    if jenis:
        baris = [b for b in baris if b["skin_type"] in jenis] or baris
    if umur:
        baris = [b for b in baris if b["age_group"] == kelompok_umur(umur)] or baris
    hitung = Counter(x.strip() for b in baris for x in re.split(r"\+", b["ingredients"].lower()) if x.strip())
    if hamil:
        hitung = Counter({k: v for k, v in hitung.items() if not any(r in k for r in RETINOID)})
    return [k for k, _ in hitung.most_common(n)]
