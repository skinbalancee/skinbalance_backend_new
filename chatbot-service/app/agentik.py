"""Mode agentic: LLM memilih alat, kode menjalankannya, hasilnya dikembalikan ke LLM sampai ada jawaban."""
from __future__ import annotations

import json
import logging
import re
import time
from typing import List, Optional, Tuple

from .llm import BaseLLM, LLMError
from .pengetahuan import LUAR_TOPIK, bersihkan
from .tools import DESKRIPSI_ALAT, TOOLS, Konteks

log = logging.getLogger("skinbalance.agentik")

# backend NestJS berhenti menunggu setelah 30 detik; tidak memulai langkah baru lewat batas ini
BATAS_DETIK = 18.0

INSTRUKSI = """

CARA KERJA (mode agen):
Balas HANYA satu objek JSON, pilih salah satu:
{"alat": "nama_alat", "argumen": {...}}   -> memakai satu alat, hasilnya akan diberikan kepadamu
{"jawaban": "teks untuk pengguna"}        -> jawaban akhir
{"tolak": true}                           -> pertanyaan di luar topik
- Ambil data lewat alat dulu sebelum menjawab. REFERENSI_DATA berarti isi HASIL_ALAT.
- DAFTAR_PRODUK berarti hasil alat rekomendasi_produk.
- Pakai alat seperlunya, jangan mengulang panggilan yang sama.
- Kalau keluhan pengguna belum jelas, "jawaban" boleh berupa satu pertanyaan balik setelah memakai alat.

ALAT:
"""


def perbarui_profil(sesi, pertanyaan: str) -> None:
    """Status hamil/menyusui ditentukan kode, tidak bergantung pada pilihan LLM."""
    t = pertanyaan.lower()
    if re.search(r"hamil|menyusui|bumil|busui", t):
        sesi.profil["hamil_menyusui"] = not re.search(
            r"(tidak|ga|gak|nggak|bukan|belum) (lagi |sedang )?(hamil|menyusui)", t)


def _baca(mentah: str) -> dict:
    teks = re.sub(r"^```(?:json)?|```$", "", mentah.strip()).strip()
    data = json.loads(teks)
    if not isinstance(data, dict):
        raise ValueError("balasan bukan objek JSON")
    return data


def _jalankan_alat(ctx: Konteks, nama, argumen) -> str:
    if not isinstance(nama, str) or nama not in TOOLS:
        return f"Alat tidak dikenal. Pilihan: {', '.join(TOOLS)}"
    argumen = argumen if isinstance(argumen, dict) else {}
    # LLM tidak boleh menghapus status hamil/menyusui yang sudah tercatat
    if (nama == "simpan_profil" and argumen.get("kunci") == "hamil_menyusui"
            and ctx.sesi.profil.get("hamil_menyusui")):
        return "Status hamil/menyusui sudah tercatat dan tidak diubah."
    try:
        hasil = TOOLS[nama](ctx, **argumen)
    except Exception as e:  # argumen dari LLM bisa salah bentuk
        log.warning("alat %s gagal: %s", nama, type(e).__name__)
        return f"Alat {nama} gagal. Periksa argumennya."
    ctx.alat_dipakai.append(nama)
    return hasil


def jalankan_agen(llm: BaseLLM, retriever, system: str, sesi, pertanyaan: str,
                  max_steps: int) -> Optional[Tuple[str, List[str], bool]]:
    """(jawaban, alat yang dipakai, perlu_dokter), atau None bila harus memakai alur lama."""
    ctx = Konteks(sesi, retriever)
    riwayat = "\n".join(f"Pengguna: {q}\nAsisten: {j}" for q, j in sesi.riwayat[-5:]) or "-"
    profil = json.dumps(sesi.profil, ensure_ascii=False) if sesi.profil else "-"
    pesan = [{"role": "user", "content": f"PROFIL: {profil}\nRIWAYAT:\n{riwayat}\n\nPERTANYAAN: {pertanyaan}"}]
    mulai = time.monotonic()
    for langkah in range(max_steps):
        if time.monotonic() - mulai > BATAS_DETIK:
            break
        mentah = llm.generate(system + INSTRUKSI + DESKRIPSI_ALAT, pesan, json_mode=True)
        try:
            aksi = _baca(mentah)
        except ValueError:
            log.warning("balasan agen bukan JSON")
            return None
        if aksi.get("tolak") is True:
            return LUAR_TOPIK, ctx.alat_dipakai, False
        if "alat" in aksi:
            umpan = "HASIL_ALAT:\n" + _jalankan_alat(ctx, aksi["alat"], aksi.get("argumen"))
        else:
            jawaban = aksi.get("jawaban")
            if not isinstance(jawaban, str) or not bersihkan(jawaban):
                return None
            # simpan_profil bukan sumber data
            if any(a != "simpan_profil" for a in ctx.alat_dipakai):
                return bersihkan(jawaban), ctx.alat_dipakai, ctx.perlu_dokter
            umpan = "Belum ada data. Pakai alat yang sesuai dulu sebelum menjawab."
        if langkah == max_steps - 2:
            umpan += "\n\nIni langkah terakhir: berikan \"jawaban\" sekarang."
        pesan += [{"role": "assistant", "content": mentah}, {"role": "user", "content": umpan}]
    return None
