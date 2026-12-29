from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Tuple

from . import db

log = logging.getLogger("skinbalance.dataset")


def muat_sumber(data_dir: Path) -> Dict[int, dict]:
    return {int(s["id"]): s for s in db.baris("sources.json", data_dir)}


def muat_passages(data_dir: Path, sumber: Dict[int, dict]) -> Tuple[List[dict], str]:
    """Muat dataset penuh (hasil scraping) bila ada; kalau tidak, pakai ringkasan cadangan."""
    data_dir = Path(data_dir)
    passages: List[dict] = []

    if db.ada("dataset_skinbalance.json", data_dir):
        records = db.baris("dataset_skinbalance.json", data_dir)
        for r in records:
            sid = int(r.get("sumber_id", r.get("id")))
            meta = sumber.get(sid, {})
            teks = (r.get("teks") or "").strip()
            if not teks:
                continue
            passages.append({
                "id": sid,
                "topik": r.get("topik") or meta.get("topik", ""),
                "sumber": r.get("sumber") or meta.get("sumber", ""),
                "judul": r.get("judul") or meta.get("judul", ""),
                "url": r.get("url") or meta.get("url", ""),
                "penulis_tanggal": r.get("penulis_tanggal") or meta.get("penulis_tanggal", ""),
                "teks": teks,
            })
        mode = "dataset"
        log.info("Dataset penuh dimuat: %d passage", len(passages))
    else:
        for r in db.baris("fallback.json", data_dir):
            sid, teks = int(r["id"]), r["teks"]
            meta = sumber[sid]
            passages.append({"id": sid, **{x: meta[x] for x in ("topik", "sumber", "judul", "url", "penulis_tanggal")},
                             "teks": teks})
        mode = "ringkasan"
        log.warning("dataset_skinbalance.json tidak ditemukan; memakai ringkasan cadangan (%d passage). "
                    "Jalankan: python scripts/scrape_dataset.py", len(passages))
    return passages, mode
