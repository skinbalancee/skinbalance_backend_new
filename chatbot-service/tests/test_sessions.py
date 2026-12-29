import time

from app.sessions import BatasHarian, RateLimiter, SessionStore


def test_room_tetap_ada_setelah_program_ditutup(tmp_path):
    path = str(tmp_path / "chat.db")
    toko = SessionStore(path)
    s = toko.ambil(None, "budi")
    s.profil["hamil_menyusui"] = True
    toko.simpan(s, "aku hamil", "Baik.")

    lagi = SessionStore(path)  # seperti program dibuka ulang
    r = lagi.ambil(s.id, "budi")
    assert r.profil["hamil_menyusui"] and r.riwayat == [("aku hamil", "Baik.")]
    assert lagi.daftar_room("budi")[0]["judul"] == "aku hamil"


def test_room_pengguna_lain_tidak_bisa_diakses(tmp_path):
    toko = SessionStore(str(tmp_path / "chat.db"))
    s = toko.ambil(None, "budi")
    toko.simpan(s, "halo", "Halo!")
    assert toko.pesan(s.id, "ani") is None
    assert toko.ambil(s.id, "ani").id != s.id
    assert toko.hapus(s.id, "ani") is False
    assert toko.hapus(s.id, "budi") is True and toko.daftar_room("budi") == []


def test_rate_limiter_jendela_bergulir_dan_pemangkasan():
    rl = RateLimiter(2, jendela=1)
    assert [rl.izinkan("a") for _ in range(3)] == [True, True, False]
    assert rl.izinkan("b") is True        # kunci lain tidak terpengaruh
    time.sleep(1.1)
    assert rl.izinkan("a") is True        # jendela sudah lewat
    rl._pangkas(time.time() + 5)
    assert rl._catatan == {}


def test_batas_harian_menolak_setelah_penuh():
    b = BatasHarian(2)
    assert [b.ambil() for _ in range(3)] == [True, True, False]
    assert BatasHarian(0).ambil() is True   # 0 = tanpa batas
