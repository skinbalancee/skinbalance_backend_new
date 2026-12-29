from __future__ import annotations

import json
import logging
import re
import threading
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Deque, Dict, List, Optional, Tuple

from . import db
from .schemas import ScanResult

log = logging.getLogger("skinbalance.sessions")

ID_VALID = re.compile(r"^[A-Za-z0-9_-]{8,64}$")


@dataclass
class Sesi:
    draf_terakhir: str = field(default="", kw_only=True)  # data jawaban terakhir, untuk "kenapa?"
    id: str
    user_id: Optional[str] = None
    profil: dict = field(default_factory=dict)
    scan: Optional[ScanResult] = None
    riwayat: List[Tuple[str, str]] = field(default_factory=list)   # (pertanyaan, jawaban ringkas)
    terakhir: float = field(default_factory=time.time)
    aktif: dict = field(default_factory=dict)   # intent, polarity, concern terakhir


def _ke_json(x) -> str:
    return json.dumps(x, ensure_ascii=False, default=lambda o: {"__set__": list(o)})


def _dari_json(teks):
    return json.loads(teks, object_hook=lambda d: set(d["__set__"]) if "__set__" in d else d) if teks else None


class SessionStore:
    """Room chat disimpan permanen di database, sampai pengguna menghapusnya."""

    def __init__(self, path: str = ""):
        self.path = path or db.lokasi()
        db.siapkan()
        with db.koneksi(self.path) as con:
            con.execute("CREATE TABLE IF NOT EXISTS room (id TEXT PRIMARY KEY, user_id TEXT, judul TEXT, "
                        "keadaan TEXT, dibuat DOUBLE PRECISION, diubah DOUBLE PRECISION)")
            nomor = "BIGSERIAL PRIMARY KEY" if con.postgres else "INTEGER PRIMARY KEY AUTOINCREMENT"
            con.execute(f"CREATE TABLE IF NOT EXISTS pesan (id {nomor}, "
                        "room_id TEXT, pertanyaan TEXT, jawaban TEXT, waktu DOUBLE PRECISION)")
            con.execute("CREATE INDEX IF NOT EXISTS pesan_room ON pesan (room_id, id)")

    def _room(self, con, session_id: str, user_id: Optional[str]):
        """Baris room bila ada dan boleh diakses pengguna ini."""
        r = con.execute("SELECT * FROM room WHERE id=?", (session_id,)).fetchone()
        return r if r and (not r["user_id"] or r["user_id"] == user_id) else None

    def ambil(self, session_id: Optional[str], user_id: Optional[str] = None) -> Sesi:
        sid = session_id if session_id and ID_VALID.match(session_id) else uuid.uuid4().hex
        with db.koneksi(self.path) as con:
            r = self._room(con, sid, user_id)
            if r is None:
                if con.execute("SELECT 1 FROM room WHERE id=?", (sid,)).fetchone():
                    sid = uuid.uuid4().hex  # room milik pengguna lain
                return Sesi(id=sid, user_id=user_id)
            k = _dari_json(r["keadaan"]) or {}
            terakhir = con.execute("SELECT pertanyaan, jawaban FROM pesan WHERE room_id=? "
                                   "ORDER BY id DESC LIMIT 6", (sid,)).fetchall()
        sesi = Sesi(id=sid, user_id=r["user_id"] or user_id, profil=k.get("profil", {}),
                    aktif=k.get("aktif", {}), draf_terakhir=k.get("draf", ""),
                    scan=ScanResult(**k["scan"]) if k.get("scan") else None,
                    riwayat=[(p["pertanyaan"][:400], p["jawaban"][:1200]) for p in reversed(terakhir)])
        sesi._sb_ctx = k.get("ctx", {})
        return sesi

    def simpan(self, sesi: Sesi, pertanyaan: str, jawaban: str) -> None:
        keadaan = _ke_json({"profil": sesi.profil, "aktif": sesi.aktif, "draf": sesi.draf_terakhir,
                            "scan": sesi.scan.model_dump() if sesi.scan else None,
                            "ctx": getattr(sesi, "_sb_ctx", {})})
        kini = time.time()
        with db.koneksi(self.path) as con:
            con.execute("INSERT INTO room VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT (id) DO NOTHING",
                        (sesi.id, sesi.user_id, pertanyaan[:60], keadaan, kini, kini))
            con.execute("UPDATE room SET user_id=?, keadaan=?, diubah=? WHERE id=?",
                        (sesi.user_id, keadaan, kini, sesi.id))
            con.execute("INSERT INTO pesan (room_id, pertanyaan, jawaban, waktu) VALUES (?, ?, ?, ?)",
                        (sesi.id, pertanyaan, jawaban, kini))

    def daftar_room(self, user_id: str) -> List[dict]:
        with db.koneksi(self.path) as con:
            return [dict(r) for r in con.execute(
                "SELECT id AS session_id, judul, dibuat, diubah FROM room WHERE user_id=? ORDER BY diubah DESC",
                (user_id,))]

    def pesan(self, session_id: str, user_id: Optional[str] = None) -> Optional[List[dict]]:
        with db.koneksi(self.path) as con:
            if self._room(con, session_id, user_id) is None:
                return None
            return [dict(r) for r in con.execute(
                "SELECT pertanyaan, jawaban, waktu FROM pesan WHERE room_id=? ORDER BY id", (session_id,))]

    def hapus(self, session_id: str, user_id: Optional[str] = None) -> bool:
        with db.koneksi(self.path) as con:
            if self._room(con, session_id, user_id) is None:
                return False
            con.execute("DELETE FROM pesan WHERE room_id=?", (session_id,))
            con.execute("DELETE FROM room WHERE id=?", (session_id,))
            return True


class RateLimiter:
    """Pembatas permintaan per kunci dengan jendela bergulir (default 60 detik), di memori."""

    def __init__(self, maks: int, jendela: int = 60):
        self.maks = maks
        self.jendela = jendela
        self._catatan: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._hitung = 0

    def izinkan(self, kunci: str) -> bool:
        if self.maks <= 0:
            return True
        sekarang = time.time()
        with self._lock:
            self._hitung += 1
            if self._hitung % 500 == 0:
                self._pangkas(sekarang)
            q = self._catatan[kunci]
            while q and q[0] < sekarang - self.jendela:
                q.popleft()
            if len(q) >= self.maks:
                return False
            q.append(sekarang)
            return True

    def _pangkas(self, sekarang: float) -> None:
        """Hapus kunci yang sudah lama tidak aktif supaya memori tidak membengkak."""
        for k in [k for k, q in self._catatan.items() if not q or q[-1] < sekarang - self.jendela]:
            del self._catatan[k]


class BatasHarian:
    """Penghitung global per hari (UTC) untuk membatasi biaya pemanggilan LLM."""

    def __init__(self, maks: int):
        self.maks = maks
        self._tanggal = ""
        self._n = 0
        self._lock = threading.Lock()

    def ambil(self) -> bool:
        """True bila masih ada jatah (dan jatah dipakai satu); False bila batas hari ini tercapai."""
        if self.maks <= 0:
            return True
        hari = time.strftime("%Y-%m-%d", time.gmtime())
        with self._lock:
            if hari != self._tanggal:
                self._tanggal, self._n = hari, 0
            if self._n >= self.maks:
                return False
            self._n += 1
            if self._n == self.maks:
                log.warning("Batas harian pemanggilan LLM (%d) tercapai; sisa hari ini dijawab dalam mode terbatas.", self.maks)
            return True
