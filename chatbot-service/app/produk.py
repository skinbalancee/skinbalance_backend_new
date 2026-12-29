"""Rekomendasi produk HANYA dari data/produk.csv (tanpa harga dan tautan)."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

from . import db
from .bahan import RETINOID

BERKAS = Path(__file__).resolve().parent.parent / "data" / "produk.csv"
# "kombinasi" tidak ada di data produk: didekati dengan normal dan berminyak.
KULIT = {"normal": {"normal"}, "kering": {"kering"}, "berminyak": {"berminyak"},
         "sensitif": {"sensitif"}, "kombinasi": {"normal", "berminyak"}}


def muat_produk() -> List[dict]:
    return db.baris(BERKAS.name, BERKAS.parent)


def cari_produk(masalah: str, jenis_kulit: str = "", jenis_produk: Optional[str] = None,
                hamil: bool = False, n: int = 3) -> Tuple[List[dict], bool]:
    """Kembalikan (daftar produk, cocok_jenis_kulit)."""
    ps = [p for p in muat_produk() if p["masalah_kulit"] == masalah.lower()]
    if jenis_produk:
        ps = [p for p in ps if p["jenis_produk"] == jenis_produk.lower()]
    if hamil:
        ps = [p for p in ps if not any(r in (p["produk"] + " " + p["tipe_bahan_aktif"]).lower() for r in RETINOID)]
    kulit = KULIT.get((jenis_kulit or "").strip().lower())
    cocok = [p for p in ps if kulit and p["untuk_kulit"] in kulit]
    pilihan = cocok or ps
    # Utamakan jenis produk yang berbeda-beda.
    hasil, sudah = [], set()
    for p in pilihan:
        if p["jenis_produk"] not in sudah:
            hasil.append(p)
            sudah.add(p["jenis_produk"])
    hasil += [p for p in pilihan if p not in hasil]
    return hasil[:n], bool(cocok) or not kulit
