from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional

import requests

log = logging.getLogger("skinbalance.llm")

Pesan = Dict[str, str]  # {"role": "user"|"assistant", "content": "..."}


class LLMError(RuntimeError):
    """LLM tidak bisa dipanggil (key salah, kuota habis, jaringan, dll.)."""


class BaseLLM:
    def generate(self, system: str, messages: List[Pesan], json_mode: bool = True, temperature: float = 0.2) -> str:
        raise NotImplementedError


def _kirim(url: str, headers: dict, body: dict, timeout: int = 60) -> dict:
    for percobaan in range(3):
        try:
            r = requests.post(url, headers=headers, json=body, timeout=timeout)
        except requests.RequestException as e:
            if percobaan == 2:
                raise LLMError(f"Gagal terhubung ke LLM: {type(e).__name__}") from e
            time.sleep(2 * (percobaan + 1))
            continue
        if r.status_code in (429, 500, 503) and percobaan < 2:
            time.sleep(4 * (percobaan + 1))
            continue
        if r.status_code != 200:
            # jangan log header/body yang mungkin memuat rahasia; cukup kode dan potongan pesan error
            raise LLMError(f"LLM error {r.status_code}: {r.text[:300]}")
        return r.json()
    raise LLMError("LLM tidak merespons")


class GeminiLLM(BaseLLM):
    def __init__(self, api_key: str, model: str):
        self.api_key, self.model = api_key, model

    def generate(self, system, messages, json_mode=True, temperature=0.2):
        cfg = {"temperature": temperature}
        if json_mode:
            cfg["responseMimeType"] = "application/json"
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user" if m["role"] == "user" else "model",
                          "parts": [{"text": m["content"]}]} for m in messages],
            "generationConfig": cfg,
        }
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        d = _kirim(url, {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}, body)
        try:
            parts = d["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError) as e:
            raise LLMError("Respons Gemini kosong atau diblokir") from e
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))


class AnthropicLLM(BaseLLM):
    def __init__(self, api_key: str, model: str):
        self.api_key, self.model = api_key, model

    def generate(self, system, messages, json_mode=True, temperature=0.2):
        body = {"model": self.model, "max_tokens": 1500, "temperature": temperature,
                "system": system, "messages": messages}
        d = _kirim("https://api.anthropic.com/v1/messages",
                   {"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                   body)
        return "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")


def buat_llm(settings) -> Optional[BaseLLM]:
    """Kembalikan None bila key belum diisi (aplikasi tetap jalan dalam mode terbatas)."""
    if settings.llm_provider == "gemini" and settings.gemini_api_key:
        return GeminiLLM(settings.gemini_api_key, settings.llm_model)
    if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
        return AnthropicLLM(settings.anthropic_api_key, settings.llm_model)
    log.warning("API key LLM untuk '%s' belum diisi: chatbot berjalan dalam mode terbatas.", settings.llm_provider)
    return None
