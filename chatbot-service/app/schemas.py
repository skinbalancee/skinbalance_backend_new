from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class MasalahScan(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    skor: Optional[float] = Field(default=None, ge=0, le=1)
    tingkat: Optional[str] = Field(default=None, max_length=30)


class ScanResult(BaseModel):
    """Hasil scan wajah dari model Anda. Kirim HANYA label dan skor, jangan foto."""

    scan_id: Optional[str] = Field(default=None, max_length=64)
    jenis_kulit: Optional[str] = Field(default=None, max_length=30)
    masalah: List[MasalahScan] = Field(default_factory=list, max_length=20)


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    user_id: Optional[str] = Field(default=None, max_length=64)
    message: str = Field(min_length=1, max_length=1000)
    scan: Optional[ScanResult] = None


class ScanRequest(BaseModel):
    session_id: Optional[str] = None
    user_id: Optional[str] = Field(default=None, max_length=64)
    scan: ScanResult


class Sumber(BaseModel):
    id: int
    sumber: str
    judul: str
    url: str
    penulis_tanggal: str = ""


class ChatResponse(BaseModel):
    session_id: str
    answer: str
    sources: List[Sumber]
    tools_used: List[str]
    needs_doctor: bool
    mode: str  # "agen" (normal) atau "terbatas" (LLM tidak tersedia, hanya pencarian dataset)
    disclaimer: str
