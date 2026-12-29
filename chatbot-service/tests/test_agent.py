import pytest

from app.llm import LLMError
from tests.conftest import FakeLLM


def tanya(agen, sesi, *pesan):
    return [agen.jalankan(sesi, p) for p in pesan]


def test_polaritas_dan_followup(buat_agen, sesi):
    a, b, c = tanya(buat_agen(None), sesi, "makanan apa yang bagus buat jerawat?",
                    "kalo yang dihindari?", "perawatannya gimana?")
    assert a.jawaban.startswith("Makanan yang baik untuk dicoba untuk jerawat") and "dibatasi" not in a.jawaban
    assert b.jawaban.startswith("Makanan yang sebaiknya dibatasi untuk jerawat") and "baik untuk dicoba" not in b.jawaban
    assert c.jawaban.startswith("Rutinitas pagi untuk jerawat")


def test_tidur_berapa_jam(buat_agen, sesi):
    _, h = tanya(buat_agen(None), sesi, "pola tidur buat jerawat", "berapa jam?")
    assert "7 jam" in h.jawaban.splitlines()[0]


def test_tanpa_referensi_dan_label(buat_agen, sesi):
    for h in tanya(buat_agen(None), sesi, "apa itu melasma", "boleh retinol sama vitamin c barengan?"):
        assert "[" not in h.jawaban and "http" not in h.jawaban and h.sumber_ids == [] and h.alat == []


def test_tanda_bahaya(buat_agen, sesi):
    h = buat_agen(None).jalankan(sesi, "jerawatku bernanah dan demam")
    assert h.perlu_dokter and "dokter" in h.jawaban


def test_hamil_tanpa_retinoid(buat_agen, sesi):
    h = buat_agen(None).jalankan(sesi, "aku lagi hamil, rutinitas malam buat jerawat?")
    assert "adapalene" not in h.jawaban.lower() and "dokter" in h.jawaban


def test_llm_dipakai_dan_dibersihkan(buat_agen, sesi):
    h = buat_agen(FakeLLM(["**Batasi gula** [S5]."])).jalankan(sesi, "pantangan makanan jerawat")
    assert h.jawaban == "Batasi gula." and h.mode == "agen"


def test_llm_error_tetap_menjawab(buat_agen, sesi):
    h = buat_agen(FakeLLM([LLMError("kuota")])).jalankan(sesi, "pantangan makanan jerawat")
    assert h.mode == "terbatas" and "sebaiknya dibatasi" in h.jawaban


def test_luar_topik(buat_agen, sesi):
    h = buat_agen(None).jalankan(sesi, "siapa presiden amerika")
    assert "perawatan kulit" in h.jawaban


def test_dari_percakapan_nyata(buat_agen, sesi):
    ag = buat_agen(None)
    for tanya_, awal in [
        ("Boleh tidak niacinamide dipakai bareng hyaluronic acid?", "Boleh."),
        ("Apakah aman mencampur retinol dengan AHA/BHA di malam yang sama?", "Sebaiknya tidak"),
        ("Untuk pemula, seminggu sebaiknya eksfoliasi atau pakai retinol berapa kali?", "Untuk pemula"),
        ("Makanan tinggi gula, produk susu, dan gorengan apakah benar bisa memicu jerawat?", "Bisa"),
    ]:
        assert ag.jalankan(sesi, tanya_).jawaban.startswith(awal), tanya_


def test_ciri_semua(buat_agen, sesi):
    h = buat_agen(None).jalankan(sesi, "ciri ciri kulit semua jenis dan semua masalah")
    for kata in ("normal", "kering", "berminyak", "kombinasi", "sensitif", "Bekas jerawat", "Pori besar", "Iritasi", "Penuaan", "Flek hitam"):
        assert kata in h.jawaban, kata


@pytest.mark.parametrize("pertanyaan,isi", [
    ("kacang bisa bikin jerawat ga?", "kacang"), ("telur bikin jerawat?", "telur"), ("mie instan boleh ga", "Mie instan"),
    ("stres bikin jerawat ga", "Stres"), ("olahraga bikin jerawat ga", "Olahraga"), ("odol bisa buat jerawat?", "Odol"),
    ("sunscreen perlu di dalam ruangan?", "jendela"),
])
def test_tanya_sehari_hari(buat_agen, sesi, pertanyaan, isi):
    assert isi in buat_agen(None).jalankan(sesi, pertanyaan).jawaban


def test_llm_menerima_pertanyaan_majemuk(buat_agen, sesi):
    llm = FakeLLM(["jawaban lengkap"])
    h = buat_agen(llm).jalankan(sesi, "kl lagi stres muncul jerawat, pola tidur yang bagus gimana")
    assert h.jawaban == "jawaban lengkap"


def test_kombinasi_bahan_tidak_tercampur_pertanyaan_lama(buat_agen, sesi):
    ag = buat_agen(None)
    ag.jalankan(sesi, "Boleh tidak niacinamide dipakai bareng hyaluronic acid?")
    h = ag.jalankan(sesi, "Apakah aman mencampur retinol dengan AHA/BHA di malam yang sama?")
    assert h.jawaban.startswith("Sebaiknya tidak")
    assert "niacinamide" not in h.jawaban.lower() and "Rutinitas" not in h.jawaban


def test_tindak_lanjut_satu_bahan_tetap_menyambung(buat_agen, sesi):
    ag = buat_agen(None)
    ag.jalankan(sesi, "Boleh tidak niacinamide dipakai bareng hyaluronic acid?")
    h = ag.jalankan(sesi, "kalau dicampur dengan retinol?")
    assert "retinol" in h.jawaban.lower() and "niacinamide" in h.jawaban.lower()


def test_tanpa_data_tidak_memanggil_llm(buat_agen, sesi):
    llm = FakeLLM([])
    hasil = buat_agen(llm).jalankan(sesi, "obat buat stretch mark apa?")
    assert llm.panggilan == 0
    assert "belum punya info" in hasil.jawaban


def test_masalah_baru_setelah_tanya_bahan(buat_agen, sesi):
    agen = buat_agen(None)
    agen.jalankan(sesi, "aku hamil, retinol aman?")
    assert "kusam" in agen.jalankan(sesi, "kulit kusam gimana ya").jawaban.lower()


def test_kenapa_memakai_data_sebelumnya(buat_agen, sesi):
    llm = FakeLLM(["satu", "dua"])
    agen = buat_agen(llm)
    agen.jalankan(sesi, "aku hamil, retinol aman?")
    assert agen.jalankan(sesi, "kenapa?").jawaban == "dua"
    assert "belum punya info" in agen.jalankan(sesi, "obat buat stretch mark apa?").jawaban
    assert "belum punya info" in agen.jalankan(sesi, "kenapa?").jawaban


def test_salah_ketik_retinol_saat_hamil(buat_agen, sesi):
    jawaban = buat_agen(None).jalankan(sesi, "saya sedang hamil apakah pakai retimol aman?").jawaban
    assert "belum punya info" not in jawaban
    assert "retin" in jawaban.lower()
