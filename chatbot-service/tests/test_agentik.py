from app.agent import Agen
from app.llm import LLMError
from tests.conftest import FakeLLM

PAKAI = {"alat": "cari_pengetahuan", "argumen": {"query": "jerawat"}}


def agen(retriever, sumber, llm):
    return Agen(llm, retriever, sumber, max_steps=4, agentik=True)


def test_memakai_alat_lalu_menjawab(retriever, sumber, sesi):
    llm = FakeLLM([{"alat": "lihat_hasil_scan", "argumen": {}}, PAKAI, {"jawaban": "Ini sarannya [S1]."}])
    h = agen(retriever, sumber, llm).jalankan(sesi, "kulitku kenapa ya")
    assert h.jawaban == "Ini sarannya." and h.alat == ["lihat_hasil_scan", "cari_pengetahuan"]


def test_menjawab_tanpa_alat_ditolak(retriever, sumber, sesi):
    llm = FakeLLM([{"jawaban": "karangan"}, PAKAI, {"jawaban": "dari data"}])
    assert agen(retriever, sumber, llm).jalankan(sesi, "jerawat gimana").jawaban == "dari data"


def test_alat_dan_argumen_salah(retriever, sumber, sesi):
    llm = FakeLLM([{"alat": "hapus_semua"}, {"alat": "cek_bahan", "argumen": {"x": 1}}, PAKAI, {"jawaban": "ok"}])
    assert agen(retriever, sumber, llm).jalankan(sesi, "jerawat gimana").jawaban == "ok"


def test_hamil_tidak_bisa_dihapus_llm(retriever, sumber, sesi):
    llm = FakeLLM([{"alat": "simpan_profil", "argumen": {"kunci": "hamil_menyusui", "nilai": False}},
                   PAKAI, {"jawaban": "ok"}])
    agen(retriever, sumber, llm).jalankan(sesi, "aku lagi hamil, jerawatan")
    assert sesi.profil["hamil_menyusui"] is True


def test_cadangan_saat_bukan_json(retriever, sumber, sesi):
    llm = FakeLLM(["bukan json", "jawaban alur lama"])
    assert agen(retriever, sumber, llm).jalankan(sesi, "pantangan makanan jerawat").jawaban == "jawaban alur lama"


def test_cadangan_saat_llm_error(retriever, sumber, sesi):
    llm = FakeLLM([LLMError("kuota"), LLMError("kuota")])
    h = agen(retriever, sumber, llm).jalankan(sesi, "pantangan makanan jerawat")
    assert h.mode == "terbatas" and h.jawaban


def test_loop_habis(retriever, sumber, sesi):
    llm = FakeLLM([PAKAI] * 4 + ["jawaban alur lama"])
    assert agen(retriever, sumber, llm).jalankan(sesi, "pantangan makanan jerawat").jawaban == "jawaban alur lama"


def test_bahaya_tidak_memanggil_llm(retriever, sumber, sesi):
    llm = FakeLLM([])
    assert agen(retriever, sumber, llm).jalankan(sesi, "jerawatku bernanah").perlu_dokter
