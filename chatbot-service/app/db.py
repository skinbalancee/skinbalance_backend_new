"""Database SQLite: data pengetahuan dan room chat.

Berkas di folder data/ hanya bahan isi awal; aplikasi membaca dari database.
Bila sebuah berkas diubah, tabelnya diisi ulang otomatis saat program dijalankan lagi.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import List

BASE_DIR = Path(__file__).resolve().parent.parent
DATA = BASE_DIR / "data"
_sudah_sinkron: set = set()


def lokasi() -> str:
    """PostgreSQL bila DATABASE_URL diisi; kalau tidak, berkas SQLite (dipakai tes)."""
    return os.getenv("DATABASE_URL") or os.getenv("DB_PATH") or str(BASE_DIR / "skinbalance.db")


def pakai_postgres(path: str = "") -> bool:
    return (path or lokasi()).startswith(("postgresql://", "postgres://"))


class Koneksi:
    """Menyamakan cara pakai SQLite dan PostgreSQL. Query ditulis dengan tanda '?'."""

    def __init__(self, con, postgres: bool):
        self.con, self.postgres = con, postgres

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.postgres else sql

    def execute(self, sql: str, nilai=()):
        return self.con.execute(self._sql(sql), nilai)

    def executemany(self, sql: str, daftar) -> None:
        self.con.cursor().executemany(self._sql(sql), daftar)


@contextmanager
def koneksi(path: str = ""):
    path = path or lokasi()
    if pakai_postgres(path):
        import psycopg
        from psycopg.rows import dict_row

        con = psycopg.connect(path, row_factory=dict_row, connect_timeout=5)
    else:
        con = sqlite3.connect(path, timeout=10)
        con.row_factory = sqlite3.Row
    try:
        with con:  # commit otomatis, rollback bila gagal
            yield Koneksi(con, pakai_postgres(path))
    finally:
        con.close()


def _baca_berkas(berkas: Path) -> List[dict]:
    if berkas.suffix == ".csv":
        with berkas.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    isi = json.loads(berkas.read_text(encoding="utf-8-sig"))
    if isinstance(isi, dict):  # fallback.json: {id: teks}
        return [{"id": k, "teks": v} for k, v in isi.items()]
    return isi


def _sinkron(nama: str, data_dir: Path) -> None:
    berkas = Path(data_dir) / nama
    kunci = (lokasi(), str(berkas))
    if kunci in _sudah_sinkron or not berkas.exists():
        return
    tabel = berkas.stem
    sidik = hashlib.sha256(berkas.read_bytes()).hexdigest()
    with koneksi() as con:
        con.execute("CREATE TABLE IF NOT EXISTS versi_data (tabel TEXT PRIMARY KEY, sidik TEXT)")
        lama = con.execute("SELECT sidik FROM versi_data WHERE tabel=?", (tabel,)).fetchone()
        if not lama or lama["sidik"] != sidik:
            data = _baca_berkas(berkas)
            kolom = list(dict.fromkeys(k for b in data for k in b))
            daftar = ", ".join(f'"{k}"' for k in kolom)
            tipe = ", ".join(f'"{k}" TEXT' for k in kolom)
            con.execute(f'DROP TABLE IF EXISTS "{tabel}"')
            con.execute(f'CREATE TABLE "{tabel}" (urutan INTEGER, {tipe})')
            con.executemany(
                f'INSERT INTO "{tabel}" (urutan, {daftar}) VALUES ({", ".join("?" * (len(kolom) + 1))})',
                [[i] + [None if b.get(k) is None else str(b[k]) for k in kolom] for i, b in enumerate(data)])
            con.execute("INSERT INTO versi_data VALUES (?, ?) ON CONFLICT (tabel) DO UPDATE SET sidik=excluded.sidik",
                        (tabel, sidik))
    _sudah_sinkron.add(kunci)


def ada(nama: str, data_dir: Path = DATA) -> bool:
    _sinkron(nama, data_dir)
    with koneksi() as con:
        return con.execute("SELECT 1 FROM versi_data WHERE tabel=?", (Path(nama).stem,)).fetchone() is not None


def baris(nama: str, data_dir: Path = DATA) -> List[dict]:
    _sinkron(nama, data_dir)
    with koneksi() as con:
        hasil = [dict(r) for r in con.execute(f'SELECT * FROM "{Path(nama).stem}" ORDER BY urutan')]
    for r in hasil:
        del r["urutan"]
    return hasil


def siapkan(data_dir: Path = DATA) -> None:
    """Isi semua tabel pengetahuan sekaligus saat program dijalankan."""
    for berkas in sorted(Path(data_dir).glob("*")):
        # dataset .csv isinya sama dengan .json, jadi cukup yang .json
        if berkas.suffix in (".csv", ".json") and berkas.name != "dataset_skinbalance.csv":
            _sinkron(berkas.name, Path(data_dir))
