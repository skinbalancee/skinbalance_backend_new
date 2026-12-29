from dataclasses import replace

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import FakeLLM

SCAN = {"scan_id": "x1", "jenis_kulit": "berminyak",
        "masalah": [{"label": "acne", "skor": 0.9}, {"label": "redness", "skor": 0.4}]}


def klien(settings, balasan, **kw):
    app = create_app(llm=FakeLLM(balasan), settings=replace(settings, **kw), use_default_llm=False)
    return TestClient(app), app


def test_health(settings):
    c, _ = klien(settings, [])
    d = c.get("/health").json()
    assert d["status"] == "ok" and d["passages"] >= 13


def test_chat_dengan_scan_dan_sesi_berlanjut(settings):
    c, app = klien(settings, ["Kemungkinan ada jerawat.", "Oles ulang tiap 2 jam."])
    d1 = c.post("/chat", json={"message": "apa masalah kulitku?", "scan": SCAN}).json()
    assert d1["sources"] == [] and d1["answer"] == "Kemungkinan ada jerawat."
    sid = d1["session_id"]
    r2 = c.post("/chat", json={"session_id": sid, "message": "kalau sunscreen gimana?"})
    assert r2.json()["session_id"] == sid
    assert len(app.state.store.ambil(sid).riwayat) == 2


def test_ringkasan_scan(settings):
    c, _ = klien(settings, ["Hasil scanmu menunjukkan kemungkinan jerawat."])
    assert c.post("/scan/ringkasan", json={"scan": SCAN}).status_code == 200


def test_auth(settings):
    c, _ = klien(settings, [], app_api_key="rahasia-panjang")
    assert c.post("/chat", json={"message": "halo"}).status_code == 401
    assert c.post("/chat", json={"message": "halo"}, headers={"X-API-Key": "salah"}).status_code == 401
    c2, _ = klien(settings, [], app_api_key="rahasia-panjang")
    assert c2.post("/chat", json={"message": "halo"}, headers={"X-API-Key": "rahasia-panjang"}).status_code == 200


def test_validasi_input(settings):
    c, _ = klien(settings, [])
    assert c.post("/chat", json={"message": ""}).status_code == 422
    assert c.post("/chat", json={"message": "x" * 1001}).status_code == 422
    assert c.post("/chat", json={"message": "hai", "scan": {"masalah": [{"label": "acne", "skor": 2}]}}).status_code == 422


def test_rate_limit(settings):
    c, _ = klien(settings, [], rate_limit_per_min=2)
    kode = [c.post("/chat", json={"session_id": "sesi-tetap-1234", "message": "halo"}).status_code for _ in range(3)]
    assert kode == [200, 200, 429]


def test_batas_tidak_bisa_dilewati_dengan_ganti_session_id(settings):
    c, _ = klien(settings, ["ok"] * 5, rate_limit_per_min=2)
    kode = [c.post("/chat", json={"message": "halo"}).status_code for _ in range(3)]   # tanpa session_id: sesi baru tiap kali
    assert kode == [200, 200, 429]
    kode2 = [c.post("/chat", json={"session_id": f"sesi-acak-{i}-1234", "message": "halo"}).status_code for i in range(2)]
    assert kode2 == [429, 429]


def test_batas_harian_per_ip(settings):
    c, _ = klien(settings, [], rate_limit_per_min=1000, rate_limit_per_day=3)
    kode = [c.post("/chat", json={"message": "halo"}).status_code for _ in range(4)]
    assert kode == [200, 200, 200, 429]
    r = c.post("/chat", json={"message": "halo"})
    assert r.headers["Retry-After"] == "3600"


def test_batas_llm_harian_beralih_ke_mode_terbatas(settings):
    llm = FakeLLM(["Jawaban dari LLM."])          # hanya satu balasan: panggilan kedua akan error bila LLM dipanggil lagi
    app = create_app(llm=llm, settings=replace(settings, daily_llm_cap=1), use_default_llm=False)
    c = TestClient(app)
    d1 = c.post("/chat", json={"message": "apa itu melasma?"}).json()
    d2 = c.post("/chat", json={"message": "apa itu melasma?"}).json()
    assert d1["mode"] == "agen" and d2["mode"] == "terbatas" and d2["answer"]
    assert llm.panggilan == 1


def test_ip_dari_proxy_dihitung_dari_kanan(settings):
    c, _ = klien(settings, [], rate_limit_per_min=1, proxy_hops=1)
    h = lambda xff: {"X-Forwarded-For": xff}
    assert c.post("/chat", json={"message": "halo"}, headers=h("palsu-1, 5.5.5.5")).status_code == 200
    assert c.post("/chat", json={"message": "halo"}, headers=h("palsu-2, 5.5.5.5")).status_code == 429   # IP asli sama
    assert c.post("/chat", json={"message": "halo"}, headers=h("palsu-3, 6.6.6.6")).status_code == 200   # IP lain


def test_header_proxy_diabaikan_bila_tidak_dipercaya(settings):
    c, _ = klien(settings, [], rate_limit_per_min=1, proxy_hops=0)
    assert c.post("/chat", json={"message": "halo"}, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert c.post("/chat", json={"message": "halo"}, headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 429


def test_hapus_sesi(settings):
    c, app = klien(settings, [])
    sid = c.post("/chat", json={"message": "halo", "scan": SCAN}).json()["session_id"]
    assert c.delete(f"/sesi/{sid}").json() == {"dihapus": True}
    assert app.state.store.ambil(sid).scan is None      # dibuat baru, kosong


def test_tanpa_llm_tetap_menjawab(settings):
    app = create_app(llm=None, settings=settings, use_default_llm=False)
    r = TestClient(app).post("/chat", json={"message": "apa itu melasma?"})
    assert r.status_code == 200 and r.json()["mode"] == "terbatas" and r.json()["sources"] == []
