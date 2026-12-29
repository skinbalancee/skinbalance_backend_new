from app.scan_mapping import keyakinan, petakan
from app.tools import (Konteks, alat_cek_bahan, alat_cek_dokter, alat_jelaskan_masalah, alat_lihat_hasil_scan,
                       alat_simpan_profil, deteksi_tanda_bahaya)


def test_petakan_label():
    assert petakan("acne") == "Jerawat"
    assert petakan("Dark_Spots") == "Flek hitam"
    assert petakan("acne scars") == "Bekas jerawat"      # kunci terpanjang menang
    assert petakan("large_pores") == "Pori besar"
    assert petakan("redness") is None
    assert petakan("dark circles") is None


def test_keyakinan():
    assert keyakinan(0.9) == "tinggi"
    assert "kemungkinan" in keyakinan(0.6)
    assert "dikonfirmasi" in keyakinan(0.2)


def test_lihat_scan_menandai_label_tak_tercakup(sesi, retriever):
    out = alat_lihat_hasil_scan(Konteks(sesi, retriever))
    assert "acne" in out and "Jerawat" in out
    assert "redness" in out and "TIDAK tercakup" in out


def test_jelaskan_masalah(sesi, retriever):
    ctx = Konteks(sesi, retriever)
    assert "[S5]" in alat_jelaskan_masalah(ctx, "acne")
    assert 5 in ctx.sumber_dipakai
    assert "TIDAK tercakup" in alat_jelaskan_masalah(ctx, "redness")


def test_cek_bahan_hamil_retinol(sesi, retriever):
    out = alat_cek_bahan(Konteks(sesi, retriever), ["retinol", "vitamin C", "AHA"], hamil_menyusui=True)
    assert "tidak untuk ibu hamil" in out and "menumpuk" in out


def test_cek_bahan_hamil_dari_profil(sesi, retriever):
    sesi.profil["hamil_menyusui"] = True
    assert "tidak untuk ibu hamil" in alat_cek_bahan(Konteks(sesi, retriever), "retinol")


def test_cek_dokter_dan_deteksi(sesi, retriever):
    ctx = Konteks(sesi, retriever)
    assert "PERLU KE DOKTER" in alat_cek_dokter(ctx, "jerawat bernanah dan demam")
    assert ctx.perlu_dokter
    assert deteksi_tanda_bahaya("wajahku bengkak") == ["bengkak"]
    assert deteksi_tanda_bahaya("jerawat biasa") == []


def test_simpan_profil(sesi, retriever):
    ctx = Konteks(sesi, retriever)
    alat_simpan_profil(ctx, "masalah", ["jerawat"])
    alat_simpan_profil(ctx, "masalah", "jerawat")      # tidak dobel
    alat_simpan_profil(ctx, "hamil_menyusui", "ya")
    assert sesi.profil == {"masalah": ["jerawat"], "hamil_menyusui": True}
    assert "tidak dikenal" in alat_simpan_profil(ctx, "alamat", "x")
