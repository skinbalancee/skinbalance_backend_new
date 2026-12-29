from app.produk import cari_produk, muat_produk


def test_hanya_produk_dari_katalog():
    nama = {p["produk"] for p in muat_produk()}
    ps, _ = cari_produk("jerawat", "berminyak")
    assert ps and all(p["produk"] in nama for p in ps)


def test_tanda_jenis_kulit_tidak_cocok():
    for m in ["jerawat", "bekas jerawat", "flek hitam", "pori besar", "iritasi", "penuaan"]:
        for j in ["normal", "kering", "berminyak", "sensitif", "kombinasi"]:
            ps, cocok = cari_produk(m, j)
            boleh = {"normal", "berminyak"} if j == "kombinasi" else {j}
            assert ps and (not cocok or all(p["untuk_kulit"] in boleh for p in ps))
