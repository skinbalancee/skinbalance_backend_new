import json
import os
import tempfile
from dataclasses import replace

import pytest

# tes memakai database sementara, bukan database asli
os.environ["DATABASE_URL"] = os.getenv("TES_DATABASE_URL", "")
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "tes.db")

from app.agent import Agen
from app.config import Settings
from app.dataset import muat_passages, muat_sumber
from app.llm import BaseLLM, LLMError
from app.retriever import Retriever
from app.schemas import ScanResult
from app.sessions import Sesi


class FakeLLM(BaseLLM):
    """LLM tiruan: memutar daftar balasan yang sudah ditentukan, satu per panggilan."""

    def __init__(self, balasan):
        self.balasan = list(balasan)
        self.panggilan = 0

    def generate(self, system, messages, json_mode=True, temperature=0.2):
        if self.panggilan >= len(self.balasan):
            raise AssertionError("FakeLLM kehabisan balasan")
        b = self.balasan[self.panggilan]
        self.panggilan += 1
        if isinstance(b, Exception):
            raise b
        return b if isinstance(b, str) else json.dumps(b)


@pytest.fixture(scope="session")
def settings():
    return Settings(app_api_key="", rate_limit_per_min=1000)


@pytest.fixture(scope="session")
def sumber(settings):
    return muat_sumber(settings.data_dir)


@pytest.fixture(scope="session")
def retriever(settings, sumber):
    passages, _ = muat_passages(settings.data_dir, sumber)
    return Retriever(passages)


@pytest.fixture
def sesi():
    s = Sesi(id="sesi-uji-12345")
    s.scan = ScanResult(jenis_kulit="berminyak", masalah=[
        {"label": "acne", "skor": 0.87, "tingkat": "sedang"},
        {"label": "dark_spots", "skor": 0.62},
        {"label": "redness", "skor": 0.41},
    ])
    return s


@pytest.fixture
def buat_agen(retriever, sumber):
    return lambda llm: Agen(llm, retriever, sumber, max_steps=5)
