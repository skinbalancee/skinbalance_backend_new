from app.bahan import cari_bahan


def test_semua_kelas_punya_rekomendasi():
    for m in ["jerawat", "bekas jerawat", "flek hitam", "pori besar", "iritasi", "penuaan"]:
        for j in ["normal", "kering", "berminyak", "sensitif", "kombinasi"]:
            assert cari_bahan(j, m), (j, m)


def test_hamil_tanpa_retinoid():
    assert not any("retin" in b for b in cari_bahan("normal", "penuaan", hamil=True, n=20))
