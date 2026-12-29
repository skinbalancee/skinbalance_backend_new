from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # python-dotenv opsional
    pass

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_BAWAAN = {"gemini": "gemini-3.5-flash-lite", "anthropic": "claude-haiku-5-5"}


@dataclass
class Settings:
    llm_provider: str = "gemini"
    llm_model: str = ""
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    app_api_key: str = ""
    data_dir: Path = BASE_DIR / "data"
    max_steps: int = 6
    agentik: bool = False
    rate_limit_per_min: int = 20        # per IP
    rate_limit_per_day: int = 300       # per IP, jendela bergulir 24 jam
    daily_llm_cap: int = 2000           # total permintaan yang boleh memanggil LLM per hari (0 = tanpa batas)
    session_ttl_min: int = 120
    max_sessions: int = 5000
    proxy_hops: int = 0                 # jumlah proxy tepercaya di depan server (0 = baca IP langsung)
    allowed_origins: List[str] = field(default_factory=list)


def load_settings() -> Settings:
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()]
    return Settings(
        llm_provider=provider,
        llm_model=os.getenv("LLM_MODEL", "").strip() or MODEL_BAWAAN.get(provider, ""),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip(),
        app_api_key=os.getenv("APP_API_KEY", "").strip(),
        data_dir=Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))),
        max_steps=int(os.getenv("MAX_STEPS", "6")),
        agentik=os.getenv("AGENTIK", "1").strip() == "1",
        rate_limit_per_min=int(os.getenv("RATE_LIMIT_PER_MIN", "20")),
        rate_limit_per_day=int(os.getenv("RATE_LIMIT_PER_DAY", "300")),
        daily_llm_cap=int(os.getenv("DAILY_LLM_CAP", "2000")),
        session_ttl_min=int(os.getenv("SESSION_TTL_MIN", "120")),
        max_sessions=int(os.getenv("MAX_SESSIONS", "5000")),
        proxy_hops=int(os.getenv("PROXY_HOPS", "0")),
        allowed_origins=origins,
    )
