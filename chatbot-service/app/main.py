from __future__ import annotations

import hmac
import logging
from dataclasses import replace
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

from .agent import Agen
from .config import Settings, load_settings
from .dataset import muat_passages, muat_sumber
from .llm import BaseLLM, buat_llm
from .retriever import Retriever
from .schemas import ChatRequest, ChatResponse, ScanRequest, Sumber
from .sessions import BatasHarian, RateLimiter, SessionStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("skinbalance.api")

DISCLAIMER = "Informasi umum, bukan diagnosis dan bukan pengganti konsultasi dokter."
PESAN_RINGKASAN = "Tolong jelaskan hasil scan wajah saya dan langkah perawatan awal yang sesuai."


def create_app(llm: Optional[BaseLLM] = None, settings: Optional[Settings] = None, use_default_llm: bool = True) -> FastAPI:
    settings = settings or load_settings()
    sumber = muat_sumber(settings.data_dir)
    passages, mode_data = muat_passages(settings.data_dir, sumber)
    retriever = Retriever(passages)
    if llm is None and use_default_llm:
        llm = buat_llm(settings)
    agen = Agen(llm, retriever, sumber, max_steps=settings.max_steps,
                agentik=settings.agentik)
    agen_terbatas = Agen(None, retriever, sumber, max_steps=settings.max_steps)   # tanpa LLM (biaya nol)
    store = SessionStore()
    limiter_menit = RateLimiter(settings.rate_limit_per_min, 60)
    limiter_hari = RateLimiter(settings.rate_limit_per_day, 86400)
    batas_llm = BatasHarian(settings.daily_llm_cap)

    app = FastAPI(title="SkinBalance Chatbot API", version="1.0.0")
    app.state.store, app.state.agen, app.state.settings = store, agen, settings
    if settings.allowed_origins:
        app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                           allow_methods=["POST", "DELETE", "GET"], allow_headers=["*"])

    def cek_auth(x_api_key: Optional[str]) -> None:
        if settings.app_api_key and not hmac.compare_digest((x_api_key or "").encode(), settings.app_api_key.encode()):
            raise HTTPException(status_code=401, detail="API key tidak valid")

    def klien_ip(request: Request) -> str:
        """IP klien. Header X-Forwarded-For hanya dipercaya bila PROXY_HOPS > 0 (server berada di belakang proxy
        tepercaya); nilai yang dipakai dihitung dari kanan, karena bagian kiri bisa dipalsukan klien."""
        langsung = request.client.host if request.client else "?"
        hops = settings.proxy_hops
        if hops > 0:
            bagian = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
            if len(bagian) >= hops:
                return bagian[-hops]
        return langsung

    def proses(request: Request, session_id: Optional[str], pesan: str, scan, user_id: Optional[str]) -> ChatResponse:
        # Batas dihitung per IP (bukan per sesi) dan SEBELUM sesi dibuat, supaya mengganti session_id tidak melewatinya.
        ip = klien_ip(request)
        if not limiter_menit.izinkan(ip):
            raise HTTPException(status_code=429, detail="Terlalu banyak permintaan, coba lagi sebentar.",
                                headers={"Retry-After": "60"})
        if not limiter_hari.izinkan(ip):
            raise HTTPException(status_code=429, detail="Batas pemakaian harian tercapai, coba lagi besok.",
                                headers={"Retry-After": "3600"})
        sesi = store.ambil(session_id, user_id)
        if scan is not None:
            sesi.scan = scan
        # Bila jatah LLM hari ini habis, tetap menjawab dari data (mode terbatas) agar biaya tidak membengkak.
        pakai = agen if (llm is None or batas_llm.ambil()) else agen_terbatas
        hasil = pakai.jalankan(sesi, pesan)
        store.simpan(sesi, pesan, hasil.jawaban)
        # log tanpa isi pesan dan tanpa data scan
        log.info("chat sesi=%s mode=%s alat=%s dokter=%s", sesi.id[:6], hasil.mode, hasil.alat, hasil.perlu_dokter)
        return ChatResponse(
            session_id=sesi.id,
            answer=hasil.jawaban,
            sources=[Sumber(**{k: sumber[i].get(k, "") for k in ("sumber", "judul", "url", "penulis_tanggal")}, id=i)
                     for i in hasil.sumber_ids],
            tools_used=hasil.alat,
            needs_doctor=hasil.perlu_dokter,
            mode=hasil.mode,
            disclaimer=DISCLAIMER,
        )

    @app.get("/health")
    def health():
        return {"status": "ok", "llm": "aktif" if llm else "tidak aktif (mode terbatas)",
                "dataset": mode_data, "passages": len(passages)}

    @app.post("/chat", response_model=ChatResponse)
    def chat(req: ChatRequest, request: Request, x_api_key: Optional[str] = Header(default=None)):
        cek_auth(x_api_key)
        return proses(request, req.session_id, req.message, req.scan, req.user_id)

    @app.post("/scan/ringkasan", response_model=ChatResponse)
    def ringkasan_scan(req: ScanRequest, request: Request, x_api_key: Optional[str] = Header(default=None)):
        """Dipanggil aplikasi tepat setelah scan: chatbot langsung menjelaskan hasilnya."""
        cek_auth(x_api_key)
        return proses(request, req.session_id, PESAN_RINGKASAN, req.scan, req.user_id)

    @app.get("/rooms")
    def daftar_room(user_id: str, x_api_key: Optional[str] = Header(default=None)):
        cek_auth(x_api_key)
        return {"rooms": store.daftar_room(user_id)}

    @app.get("/rooms/{session_id}/pesan")
    def isi_room(session_id: str, user_id: Optional[str] = None, x_api_key: Optional[str] = Header(default=None)):
        cek_auth(x_api_key)
        pesan = store.pesan(session_id, user_id)
        if pesan is None:
            raise HTTPException(status_code=404, detail="Room tidak ditemukan")
        return {"session_id": session_id, "pesan": pesan}

    @app.delete("/sesi/{session_id}")
    def hapus_sesi(session_id: str, user_id: Optional[str] = None, x_api_key: Optional[str] = Header(default=None)):
        """Hapus satu room beserta profil, hasil scan, dan riwayatnya."""
        cek_auth(x_api_key)
        return {"dihapus": store.hapus(session_id, user_id)}

    return app


_app = None


def __getattr__(nama):
    """`uvicorn app.main:app` memanggil ini; aplikasi baru dibuat saat dibutuhkan (bukan saat import)."""
    global _app
    if nama == "app":
        if _app is None:
            _app = create_app()
        return _app
    raise AttributeError(nama)
