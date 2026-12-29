from __future__ import annotations

import re
from functools import lru_cache
from typing import List, Tuple

from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class Retriever:
    """Pencari passage berbasis Sastrawi + TF-IDF + cosine similarity."""

    def __init__(self, passages: List[dict]):
        self.passages = passages
        self._stemmer = StemmerFactory().create_stemmer()
        self._stop = StopWordRemoverFactory().create_stop_word_remover()
        self._stem = lru_cache(maxsize=None)(self._stemmer.stem)
        korpus = [self.preprocess(f"{p['topik']} {p['judul']} {p['teks']}") for p in passages]
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self.X = self.vectorizer.fit_transform(korpus)

    def preprocess(self, teks: str) -> str:
        teks = re.sub(r"[^a-z0-9\s]", " ", teks.lower())
        teks = self._stop.remove(re.sub(r"\s+", " ", teks).strip())
        return " ".join(self._stem(k) for k in teks.split())

    def retrieve(self, query: str, k: int = 3, ambang: float = 0.08) -> List[Tuple[float, dict]]:
        q = self.vectorizer.transform([self.preprocess(query)])
        skor = cosine_similarity(q, self.X).ravel()
        hasil, dipakai = [], set()
        for i in skor.argsort()[::-1]:
            if skor[i] < ambang or (hasil and skor[i] < 0.5 * hasil[0][0]):
                break
            if self.passages[i]["id"] in dipakai:   # satu passage per sumber agar variatif
                continue
            dipakai.add(self.passages[i]["id"])
            hasil.append((float(skor[i]), self.passages[i]))
            if len(hasil) == k:
                break
        return hasil

    def by_topik(self, topik: str, k: int = 2) -> List[dict]:
        return [p for p in self.passages if p["topik"].lower() == topik.lower()][:k]
