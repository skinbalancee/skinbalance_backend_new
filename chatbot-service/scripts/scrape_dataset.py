"""Ambil teks 13 artikel sumber lalu simpan sebagai data/dataset_skinbalance.json dan .csv.

    python scripts/scrape_dataset.py

Sumber yang gagal diakses memakai ringkasan cadangan (data/fallback.json). Periksa hasilnya sebelum dipakai:
buka CSV, baca passage-nya, hapus baris yang bukan isi artikel (menu, iklan, dsb.).
Periksa juga ketentuan penggunaan tiap situs sebelum aplikasi dipublikasikan.
"""
import csv
import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

DATA = Path(__file__).resolve().parent.parent / "data"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
           "Accept-Language": "id-ID,id;q=0.9,en;q=0.8"}
NOISE = ["baca juga", "baca selengkapnya", "cookie", "iklan", "download aplikasi", "hak cipta", "copyright",
         "ikuti kami", "langganan", "newsletter", "disclaimer", "syarat dan ketentuan", "kebijakan privasi"]


def ambil_teks(url: str):
    r = requests.get(url, headers=HEADERS, timeout=20)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form", "noscript"]):
        tag.decompose()
    root = soup.find("article") or soup.find("main") or soup.body or soup
    blok = []
    for el in root.find_all(["h2", "h3", "p", "li"]):
        t = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if len(t) < 25 or any(n in t.lower() for n in NOISE):
            continue
        blok.append(t)
    return blok


def potong(blok, max_char=600):
    hasil, buf = [], ""
    for t in blok:
        if len(buf) + len(t) + 1 > max_char and buf:
            hasil.append(buf.strip())
            buf = ""
        buf += " " + t
    if buf.strip():
        hasil.append(buf.strip())
    return [h for h in hasil if len(h) >= 60]


def main():
    sumber = json.load(open(DATA / "sources.json", encoding="utf-8"))
    fallback = json.load(open(DATA / "fallback.json", encoding="utf-8"))
    rows = []
    for s in sumber:
        potongan, status = [], ""
        try:
            potongan = potong(ambil_teks(s["url"]))
            status = f"OK ({len(potongan)} passage)" if len(potongan) >= 3 else "terlalu sedikit"
        except Exception as e:
            status = f"gagal: {type(e).__name__}"
        if len(potongan) < 3:
            potongan = [fallback[str(s["id"])]]
            status += " -> pakai ringkasan"
        for t in potongan:
            rows.append({"passage_id": len(rows) + 1, "sumber_id": s["id"], "topik": s["topik"], "sumber": s["sumber"],
                         "judul": s["judul"], "url": s["url"], "penulis_tanggal": s["penulis_tanggal"], "teks": t})
        print(f"S{s['id']:<3} {s['sumber']:<22} {s['topik']:<16} {status}")
        time.sleep(1)
    with open(DATA / "dataset_skinbalance.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    with open(DATA / "dataset_skinbalance.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"\nTersimpan {len(rows)} passage di {DATA}")


if __name__ == "__main__":
    main()
