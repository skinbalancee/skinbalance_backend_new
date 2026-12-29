"""Memahami pertanyaan (topik, polaritas, masalah kulit, lanjutan) dan menyusun jawaban dari CSV."""
from __future__ import annotations

import json
import re
import weakref
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .bahan import RETINOID, cari_bahan
from . import db
from .produk import cari_produk, muat_produk
from .scan_mapping import petakan
from .tools import Konteks, alat_cek_bahan, deteksi_tanda_bahaya

DATA = Path(__file__).resolve().parent.parent / "data"
BERKAS = ("pola_tidur.csv", "pola_makan.csv", "panduan_perawatan.csv")
TIDAK_ADA = (
    "Maaf, saat ini aku belum punya informasi yang cukup untuk menjawab hal itu. "
    "Coba ceritakan sedikit lebih spesifik atau tanyakan topik perawatan kulit lainnya, ya."
)
LUAR_TOPIK = (
    "Aku fokus membantu seputar perawatan kulit, bahan aktif, rekomendasi produk, pola tidur, "
    "dan pola makan untuk kulit. Ada topik tertentu yang ingin kamu bahas?"
)

MASALAH = [  # urutan penting: "bekas jerawat" harus dicek sebelum "jerawat"
    ("bekas jerawat", r"bekas\s+(je?rawat|acne)|bopeng|acne scars?|noda bekas|\bpi[he]\b"),
    ("jerawat", r"je?rawat|jrawat|\bacne\b|be?runtus|komedo"),
    ("flek hitam", r"\bflek|melasma|noda hitam|dark ?spots?|hiperpigmentasi"),
    ("pori besar", r"\bpori"),
    ("dehidrasi", r"dehidrasi|ketarik"),
    ("iritasi", r"iritasi|perih|kemerahan|merah-merah|\bruam|gatal|mengelupas|terkelupas|bengkak|terbakar"),
    ("penuaan", r"penuaan|keriput|kerutan|garis halus|aging|kendur|awet muda"),
    ("kusam", r"kusam|mencerahkan|glowing"),
    ("mata panda", r"mata panda|lingkar (hitam )?mata|kantung mata|mata bengkak"),
]
IRITASI_AKUT = (
    r"iritasi|perih|\bruam|gatal|mengelupas|terkelupas|bengkak|terbakar|"
    r"panas|bruntus merah|lagi merah|sedang merah|memerah"
)
KEMERAHAN_SENSITIF = r"(gampang|mudah|sering|cenderung|agak)\s+(kemerahan|merah)"

JENIS = [
    ("berminyak", r"(?<!makanan )berminyak|minyakan|\boily\b"),
    ("kering", r"\bkering\b|\bdry\b"),
    ("kombinasi", r"kombinasi|combination"),
    ("sensitif", r"sensitif|sensitive"),
    ("normal", r"kulit(ku| saya| aku)?\s+normal"),
]
AVOID = (
    r"hindari|pantang|jangan|\b(ga|gak|gk|nggak|enggak|tidak|tdk|ngga) (boleh|baik|bagus)|"
    r"dilarang|pemicu|memicu|memperparah|kurangi|batasi|\bburuk|\bbahaya|yang bikin|"
    r"bikin (je?rawat|kusam|flek|iritasi)|penyebab"
)
HELP = r"\bboleh\b|bagus|\bbaik\b|anjur|disarankan|membantu|\bcocok|dikonsumsi|dimakan|sebaiknya"
MAKAN = (
    r"\bmakan|makanan|minum|\bdiet\b|konsumsi|nutrisi|\bbuah|sayur|coklat|cokelat|\bsusu\b|\bgula\b|"
    r"manis|whey|air putih|berapa (liter|gelas)|gorengan|pedas|sambal|\bkopi|alkohol|\bboba|keju|"
    r"yogurt|seafood|kacang|alpukat|durian|\bmie\b"
)
TIDUR = r"tidur|begadang|insomnia|\bbantal"
PERAWATAN = (
    r"rutinitas|urutan|perawatan|rawat|skincare|skin care|\bpagi\b|\bmalam\b|mengatasi|ngatasi|"
    r"atasi|hilang(in|kan)|ngilangin|obati|berapa kali"
)
SUMBER = (
    r"\b(jurnal|sumber(\s+ilmiah|nya)?|referensi|literatur|daftar pustaka|sitasi|paper|artikel ilmiah)\b|"
    r"(dari|apa|mana)\s+(studi|penelitian)"
)
BAHAN_DIKENAL = [
    "retinol", "retinoid", "niacinamide", "vitamin c", "vit c", "aha", "bha", "pha",
    "salicylic", "salisilat", "glycolic", "hyaluronic", "ceramide", "azelaic",
    "benzoyl", "ferulic", "arbutin", "kojic", "centella",
]
PETA_BAHAN = {
    "retinol": r"retinol|retinoid",
    "vitamin c": r"vit(amin)? c\b|ascorbic",
    "aha": r"\baha\b|glycolic|lactic|mandelic",
    "bha": r"\bbha\b|salicylic|salisilat",
    "pha": r"\bpha\b|gluconolactone",
    "niacinamide": r"niacinamide",
    "hyaluronic": r"hyaluron|asam hialuronat",
    "benzoyl": r"benzoyl",
    "ceramide": r"ceramide",
    "azelaic": r"azelaic",
    "ferulic": r"ferulic",
    "arbutin": r"arbutin",
    "kojic": r"kojic",
    "centella": r"centella|\bcica\b",
    "eksfoliasi": r"eksfolia\w*|peeling|toner\s+eksfo\w*",
}
BAHAN_KERAS = {"retinol", "aha", "bha", "eksfoliasi", "benzoyl"}
LANJUTAN = r"^\s*(kalo|kalau|klo|terus|trus|lalu|dan|yang|yg)\b|nya\b|\bitu\b|^\s*gimana|\bjuga\b"
EXCLUDE_SHOWN = r"\bselain(\s+itu|\s+ini)?\b|\byang lain\b|\bopsi lain\b|\balternatif\b|\bada lagi\b|\blainnya\b"
LANJUTAN_PRODUK = (
    EXCLUDE_SHOWN
    + r"|rekomendasi(\s+dari\s+kamu)?|saran(\s+dari\s+kamu)?|\byang mana\b"
)
LANJUTAN_ALASAN = r"^\s*(kenapa|mengapa|kok\b|maksudnya|jelaskan|bisa jelaskan|alasan)|\bbukti kuat\b"
MAU_GABUNG = r"\bsekaligus\b|\bsekalian\b|\bdan juga\b|\bplus\b|\bbeserta\b|\byang juga\b"
TANYA_ADA = (
    r"(apakah|apa)\s+(tidak|ga|gak|nggak|belum)\s+ada|"
    r"\b(tidak|ga|gak|nggak|belum)\s+ada\b|\bada\s+(tidak|ga|gak|nggak)\b"
)
TANYA_WAKTU = r"kapan\s+(waktu|pakai|dipakai)|waktu\s+pakai|dipakai\s+kapan|pagi\s+atau\s+malam"
RUJUK_BAHAN = r"gabung|bareng|campur|kombinasi|dipakai sama|barengan|tumpuk|nya\b|\bitu\b"

_CTX_FALLBACK: "weakref.WeakKeyDictionary[object, dict]" = weakref.WeakKeyDictionary()


def cari(pola: str, teks: str) -> bool:
    return re.search(pola, teks) is not None


def _ambil_ctx(sesi, boleh_reset: bool = False) -> dict:
    """State tambahan lintas giliran tanpa mengotori sesi.profil dan aman dari overwrite sesi.aktif."""
    try:
        ctx = getattr(sesi, "_sb_ctx", None)
        if ctx is None:
            ctx = {}
            setattr(sesi, "_sb_ctx", ctx)
    except (AttributeError, TypeError, ValueError):
        try:
            ctx = _CTX_FALLBACK.get(sesi)
            if ctx is None:
                ctx = {}
                _CTX_FALLBACK[sesi] = ctx
        except TypeError:
            return {}
    aktif = getattr(sesi, "aktif", None) or {}
    if boleh_reset and not aktif and ctx.get("seen_aktif"):
        ctx.clear()
    elif aktif:
        ctx["seen_aktif"] = True
    return ctx


def _ekstrak_bahan(teks: str) -> List[str]:
    return [nama for nama, pola in PETA_BAHAN.items() if cari(pola, teks)]


def _ekstrak_jenis_produk(teks: str) -> Optional[str]:
    for jp in ("moisturizer", "toner", "serum", "facial wash", "eksfoliator", "cleanser", "sunscreen"):
        if cari(rf"\b{re.escape(jp)}\b", teks):
            return jp
    if cari(r"\bpelemba[pb]\b", teks):
        return "moisturizer"
    if cari(r"\b(sabun|pencuci muka)\b", teks):
        return "facial wash"
    if cari(r"\b(tabir surya|sunblock)\b", teks):
        return "sunscreen"
    return None


def _gabung_unik(lama: List[str], baru: List[str]) -> List[str]:
    return list(dict.fromkeys([*lama, *baru]))


class Pengetahuan:
    def __init__(self, data_dir: Path = DATA):
        self.data_dir = Path(data_dir)

    @property
    def baris(self) -> List[dict]:
        """Dibaca dari database setiap kali dipakai, tidak disimpan di objek."""
        return [b for nama in BERKAS for b in db.baris(nama, self.data_dir)]

    def ambil(self, kategori: str, concern: str = "umum", jenis: str = "semua", **syarat) -> List[dict]:
        return [
            b for b in self.baris
            if b["kategori"] == kategori and b["concern"] == concern and b["jenis_kulit"] == jenis
            and all(b.get(k) in (v if isinstance(v, tuple) else (v,)) for k, v in syarat.items())
        ]

    def cocok_kata(self, teks: str, kategori: str, concern: str) -> List[dict]:
        """Baris yang kata kuncinya disebut di pertanyaan."""
        return [
            b for b in self.baris
            if b["kategori"] == kategori and b["concern"] in (concern, "umum")
            and any(k.strip() and cari(rf"\b{re.escape(k.strip())}\b", teks) for k in b.get("kata_kunci", "").split(";"))
        ]


def _ambil_satu(p: Pengetahuan, kategori: str, concern: str = "umum", jenis: str = "semua", **syarat) -> Optional[str]:
    baris = p.ambil(kategori, concern, jenis, **syarat)
    return baris[0]["jawaban"] if baris else None


def _muat_sumber(data_dir: Path = DATA) -> List[dict]:
    """Muat sources.json secara defensif (mendukung bentuk list maupun dict)."""
    if not db.ada("sources.json", data_dir):
        return []
    raw = db.baris("sources.json", data_dir)

    items: List[dict] = []
    if isinstance(raw, list):
        for idx, x in enumerate(raw, 1):
            if isinstance(x, dict):
                items.append(x)
            elif isinstance(x, str):
                items.append({"id": f"S{idx}", "judul": x})
    elif isinstance(raw, dict):
        if len(raw) == 1 and isinstance(next(iter(raw.values())), list):
            for idx, x in enumerate(next(iter(raw.values())), 1):
                if isinstance(x, dict):
                    items.append(x)
                elif isinstance(x, str):
                    items.append({"id": f"S{idx}", "judul": x})
        else:
            for k, v in raw.items():
                if isinstance(v, dict):
                    items.append({"id": str(k), **v})
                elif isinstance(v, str):
                    items.append({"id": str(k), "judul": v})
    return items


def _format_entri_sumber(entri: dict) -> str:
    judul = entri.get("judul") or entri.get("title") or entri.get("nama") or entri.get("name") or ""
    penulis = entri.get("penulis") or entri.get("author") or entri.get("authors") or ""
    tahun = entri.get("tahun") or entri.get("year") or ""
    jurnal = entri.get("jurnal") or entri.get("journal") or entri.get("penerbit") or entri.get("publisher") or ""
    url = entri.get("url") or entri.get("link") or entri.get("doi") or ""

    if not any([judul, penulis, jurnal, url]):
        nilai = [str(v).strip() for k, v in entri.items() if k != "id" and v]
        return " — ".join(nilai)

    bagian = []
    if judul:
        bagian.append(str(judul).strip())
    meta = ", ".join(str(x).strip() for x in (penulis, jurnal, tahun) if x)
    if meta:
        bagian.append(f"({meta})")
    teks = " ".join(bagian) if bagian else ""
    if url:
        teks = f"{teks} — {url}".strip(" —")
    return teks


def _cari_sumber_topik(p: Pengetahuan, topik: Optional[str], concern: Optional[str]) -> Tuple[List[str], List[str]]:
    """Kembalikan (daftar_sumber_terformat, catatan_studi_terkait)."""
    sumber_all = _muat_sumber(p.data_dir)
    catatan_list: List[str] = []
    kode_terkait: Set[str] = set()

    kategori_map = {"tidur": "tidur", "makan": "makan", "perawatan": "perawatan", "bahan": "perawatan"}
    kat = kategori_map.get(topik or "")
    baris_relevan: List[dict] = []
    if kat:
        c_cari = concern if concern and concern != "umum" else "umum"
        baris_relevan = [b for b in p.baris if b["kategori"] == kat and b["concern"] in (c_cari, "umum")]
    for b in baris_relevan:
        cs = (b.get("catatan_studi") or "").strip()
        if cs and cs not in catatan_list:
            catatan_list.append(cs)
        for col, val in b.items():
            if not val:
                continue
            if any(k in col.lower() for k in ("sumber", "source", "ref", "jurnal", "catatan", "jawaban")):
                for m in re.findall(r"\bS\d+\b", str(val)):
                    kode_terkait.add(m.upper())

    kata_topik = {
        "tidur": ("tidur", "sleep", "circadian", "sirkadian", "begadang", "insomnia", "melatonin", "deprivation"),
        "makan": ("makan", "diet", "glycemic", "glikemik", "dairy", "susu", "gula", "nutrition", "nutrisi", "omega"),
        "bahan": ("retino", "niacinamide", "salicylic", "sunscreen", "spf", "vitamin c", "aha", "bha", "ceramide"),
        "perawatan": ("skincare", "barrier", "moistur", "cleanser", "acne", "jerawat", "dermatitis", "skin"),
    }.get(topik or "", ())

    cocok: List[str] = []
    for entri in sumber_all:
        blob = " ".join(str(v) for v in entri.values() if v).lower()
        eid = str(entri.get("id") or entri.get("kode") or entri.get("source_id") or "").strip().upper()
        if (eid and eid in kode_terkait) or (kata_topik and any(k in blob for k in kata_topik)):
            hasil_fmt = _format_entri_sumber(entri)
            if hasil_fmt and hasil_fmt not in cocok:
                cocok.append(hasil_fmt)
    return cocok[:6], catatan_list[:3]


# --------------------------------------------------------------------------- memahami pertanyaan
def analisis(pertanyaan: str, sesi) -> Dict[str, Optional[str]]:
    t = pertanyaan.lower().strip()
    aktif = sesi.aktif or {}
    ctx = _ambil_ctx(sesi, boleh_reset=True)
    aktif_intent = aktif.get("intent") or ctx.get("last_intent")

    semua_concern: List[str] = []
    sisa = t
    for nama_m, pola_m in MASALAH:
        if cari(pola_m, sisa):
            semua_concern.append(nama_m)
            sisa = re.sub(pola_m, " ", sisa)

    iritasi_akut = bool(cari(IRITASI_AKUT, t))
    cenderung_kemerahan = bool(cari(KEMERAHAN_SENSITIF, t))
    if "iritasi" in semua_concern and cenderung_kemerahan and not iritasi_akut:
        semua_concern = [x for x in semua_concern if x != "iritasi"]

    concern = semua_concern[0] if semua_concern else None
    jenis = next((n for n, pola in JENIS if cari(pola, t)), None)
    polarity = "avoid" if cari(AVOID, t) else "help" if cari(HELP, t) else None
    if cari(r"hamil|menyusui|bumil|busui", t):
        sesi.profil["hamil_menyusui"] = not cari(r"(tidak|ga|gak|nggak|bukan|belum) (lagi |sedang )?(hamil|menyusui)", t)

    bahan_disebut = _ekstrak_bahan(t)
    bahan_lama = list(ctx.get("last_bahan") or [])
    # Gabungkan dengan bahan sebelumnya HANYA bila pengguna menyebut satu bahan ("kalau dicampur dengan vitamin C?").
    # Pertanyaan yang sudah menyebut pasangan lengkap (>= 2 bahan) berdiri sendiri.
    if bahan_disebut and bahan_lama and len(bahan_disebut) < 2 and cari(RUJUK_BAHAN, t):
        bahan = _gabung_unik(bahan_lama, bahan_disebut)
    elif not bahan_disebut and bahan_lama and cari(RUJUK_BAHAN, t) and aktif_intent in ("info_bahan", "cek_bahan"):
        bahan = list(bahan_lama)
    else:
        bahan = list(bahan_disebut)

    jp_disebut = _ekstrak_jenis_produk(t)
    mau_gabung = bool(cari(MAU_GABUNG, t))
    exclude_shown = bool(cari(EXCLUDE_SHOWN, t))
    minta_pilihan = bool(cari(r"rekomendasi(\s+dari\s+kamu)?|saran(\s+dari\s+kamu)?|\byang mana\b", t))
    tanya_ada = bool(cari(TANYA_ADA, t))
    tanya_waktu = bool(cari(TANYA_WAKTU, t))

    topik_sumber: Optional[str] = None
    if cari(TIDUR, t):
        topik_sumber = "tidur"
    elif cari(MAKAN, t):
        topik_sumber = "makan"
    elif bahan_disebut:
        topik_sumber = "bahan"
    elif cari(PERAWATAN, t) or concern:
        topik_sumber = "perawatan"

    intent = None
    if cari(SUMBER, t):
        intent = "sumber"
        if not topik_sumber:
            topik_sumber = ctx.get("last_topic") or (
                aktif_intent if aktif_intent in ("tidur", "makan", "perawatan", "bahan", "info_bahan", "cek_bahan") else None
            )
            if topik_sumber in ("info_bahan", "cek_bahan"):
                topik_sumber = "bahan"
    elif cari(TIDUR, t):
        intent = "tidur"
    elif (
        cari(r"produk(?! (susu|olahan|dairy))|\bmerek|\bmerk|\bbrand", t)
        or (cari(r"rekomendasi|saran", t) and jp_disebut is not None)
    ):
        intent = "produk"
    elif cari(r"skin ?barrier|lapisan pelindung", t):
        intent = "barrier"
    elif cari(r"pemula", t) and cari(r"retinol|eksfoliasi", t):
        intent = "pemula"
    elif cari(r"\bbahan\b", t) and cari(AVOID, t) and not cari(MAKAN, t):
        intent = "bahan_hindari"
    elif concern == "iritasi" and iritasi_akut and not bahan_disebut and not cari(r"gabung|campur|bareng|tumpuk", t):
        intent = "perawatan"
    elif len(bahan) >= 2 or (bahan and cari(r"gabung|bareng|campur|kombinasi|dipakai sama|barengan|tumpuk", t)):
        intent = "cek_bahan"
    elif bahan_disebut or cari(r"sunscreen|tabir surya|\bspf\b|sunblock|pencet|pecahkan", t):
        intent = "info_bahan"
    elif cari(r"\bbahan\b|kandungan|ingredient", t) and not cari(MAKAN, t):
        intent = "bahan"
    elif cari(MAKAN, t):
        intent = "makan"
    elif cari(r"jenis kulit(ku| saya| aku)? apa|(cara )?(cek|tahu|tes) jenis", t):
        intent = "cek_jenis"
    elif cari(r"\bscan\b|hasil pindai|masalah (kulit|wajah)(ku| saya| aku)", t):
        intent = "scan"
    elif cari(PERAWATAN, t):
        intent = "perawatan"

    aspek = None
    lanjutan = False
    if cari(r"berapa jam|berapa lama.*tidur|lama tidur|durasi", t):
        aspek, intent = "durasi", "tidur"
    elif cari(r"jam berapa", t) and (intent == "tidur" or aktif_intent == "tidur"):
        aspek, intent = "jam_tidur", "tidur"
    elif cari(r"berapa lama|kapan (hilang|sembuh)", t) and intent != "cek_bahan":
        aspek, intent = "waktu", "perawatan"
    elif cari(r"ke dokter|perlu dokter|kapan.*dokter", t):
        aspek, intent = "dokter", "perawatan"
    elif cari(r"apa itu|apa sih|penyebab|kenapa|\bciri", t) and intent in (None, "perawatan"):
        if intent is None and aktif_intent not in (None, "perawatan") and not (
            concern and not cari(r"bukti|jurnal|sumber|maksud", t)
        ):
            intent, lanjutan, aspek = aktif_intent, True, "alasan"
        else:
            aspek, intent = "pengertian", "perawatan"
    elif cari(r"berapa kali|seberapa sering|frekuensi", t) and intent != "pemula":
        aspek, intent = "frekuensi", "perawatan"

    pendek = len(t.split()) <= 7
    if intent is None:
        if aktif_intent == "produk" and cari(LANJUTAN_PRODUK, t):
            intent, lanjutan = "produk", True
        elif aktif_intent not in (None, "perawatan") and cari(LANJUTAN_ALASAN, t):
            intent, lanjutan, aspek = aktif_intent, True, "alasan"
        else:
            penanda = polarity or (pendek and (cari(LANJUTAN, t) or concern or jenis))
            # masalah kulit baru setelah obrolan soal bahan adalah topik baru, bukan lanjutan
            topik_baru = bool(concern) and aktif_intent in ("info_bahan", "cek_bahan", "cek_jenis", "scan") \
                and not cari(r"^\s*(kalo|kalau|klo|terus|trus|lalu|dan)\b", t)
            if topik_baru:
                intent = "perawatan"
            elif aktif_intent and (penanda or (mau_gabung and (concern or jenis))):
                intent, lanjutan = aktif_intent, True
                polarity = polarity or aktif.get("polarity")
            elif concern or jenis:
                intent = "perawatan"
    elif not polarity and pendek and cari(LANJUTAN, t) and intent == aktif_intent:
        polarity = aktif.get("polarity")

    sama_atau_kosong = intent is None or intent == aktif_intent
    rujuk = (
        lanjutan
        or (pendek and not cari(r"kesehatan kulit", t) and intent != "sumber")
        or (sama_atau_kosong and cari(r"nya\b|\b(itu|tadi)\b", t))
    )

    concerns_lama = list(ctx.get("last_concerns") or ([] if not aktif.get("concern") else [aktif["concern"]]))
    if intent == "sumber":
        concerns_baru = list(semua_concern)
    elif mau_gabung and semua_concern and (lanjutan or intent == aktif_intent or intent == "produk"):
        concerns_baru = _gabung_unik(concerns_lama, semua_concern)
    elif semua_concern:
        concerns_baru = list(semua_concern)
    elif rujuk and not (jenis and not lanjutan) and not (intent == "perawatan" and jenis and not concern):
        concerns_baru = list(concerns_lama)
    else:
        concerns_baru = []

    concern_baru = concerns_baru[0] if concerns_baru else None
    scan = sesi.scan
    if not concern_baru and intent not in ("sumber", "tidur") and scan and scan.masalah and intent and cari(r"kulitku|wajahku|hasil|scan", t):
        utama = max(scan.masalah, key=lambda m: m.skor or 0)
        topik = (petakan(utama.label) or "").lower()
        if any(topik == n for n, _ in MASALAH):
            concern_baru = topik
            concerns_baru = [topik]

    if cari(r"t[- ]?zone", t) and cari(r"kering|ketarik", t):
        jenis = "kombinasi"
    jenis_baru = jenis or sesi.profil.get("jenis_kulit") or ((scan.jenis_kulit or "").lower() if scan else "") or None
    if jenis:
        sesi.profil["jenis_kulit"] = jenis

    if intent == "produk":
        if jp_disebut:
            jp_aktif = jp_disebut
        elif lanjutan and not (t.strip() == "produk"):
            jp_aktif = ctx.get("last_jp")
        else:
            jp_aktif = None
    else:
        jp_aktif = jp_disebut

    if cenderung_kemerahan:
        ctx["cenderung_kemerahan"] = True
    if iritasi_akut:
        ctx["iritasi_aktif"] = True
    elif jenis == "sensitif" and not iritasi_akut and not concern:
        ctx["iritasi_aktif"] = False

    ctx["last_intent"] = intent or aktif_intent
    if intent == "sumber":
        ctx["last_topic"] = topik_sumber
        ctx["last_concerns"] = list(semua_concern)
        ctx["last_bahan"] = []
        ctx["last_jp"] = None
    elif intent == "tidur":
        ctx["last_topic"] = "tidur"
        ctx["last_concerns"] = list(semua_concern)
        ctx["last_bahan"] = []
    elif intent == "makan":
        ctx["last_topic"] = "makan"
        ctx["last_concerns"] = list(concerns_baru)
        ctx["last_bahan"] = []
    elif intent == "produk":
        ctx["last_topic"] = "produk"
        if concerns_baru != concerns_lama and not lanjutan and not mau_gabung:
            ctx["shown_products"] = []
        ctx["last_concerns"] = list(concerns_baru)
        if jp_disebut or not (t.strip() == "produk"):
            ctx["last_jp"] = jp_aktif
        ctx["last_bahan"] = []
    elif intent in ("info_bahan", "cek_bahan"):
        ctx["last_topic"] = "bahan"
        if bahan:
            ctx["last_bahan"] = list(bahan)
        ctx["last_concerns"] = list(concerns_baru)
    elif intent == "perawatan":
        ctx["last_topic"] = "perawatan"
        if jenis and not concern and not lanjutan:
            ctx["last_concerns"] = []
            ctx["last_bahan"] = []
            ctx["last_jp"] = None
        else:
            ctx["last_concerns"] = list(concerns_baru)
    elif intent == "scan":
        ctx["last_bahan"] = []
        ctx["last_jp"] = None

    return {
        "intent": intent,
        "polarity": polarity,
        "concern": concern_baru,
        "concerns": concerns_baru,
        "concern_disebut": concern,
        "jenis": jenis_baru,
        "jenis_disebut": jenis,
        "aspek": aspek,
        "lanjutan": lanjutan,
        "teks": t,
        "bahan": bahan,
        "bahan_disebut": bahan_disebut,
        "jenis_produk": jp_aktif,
        "exclude_shown": exclude_shown,
        "minta_pilihan": minta_pilihan,
        "tanya_ada": tanya_ada,
        "mau_gabung": mau_gabung,
        "topik_sumber": topik_sumber,
        "tanya_waktu": tanya_waktu,
        "iritasi_aktif": bool(iritasi_akut or ctx.get("iritasi_aktif")),
        "cenderung_kemerahan": bool(cenderung_kemerahan or ctx.get("cenderung_kemerahan")),
    }


# --------------------------------------------------------------------------- menyusun jawaban
def _daftar(teks: str, hamil: bool) -> str:
    butir = [x.strip() for x in teks.split(";") if x.strip()]
    if hamil:
        butir = [x for x in butir if not any(r in x.lower() for r in RETINOID)]
    return "\n".join(f"- {x}" for x in butir)


def _format_produk(items: List[dict]) -> str:
    return "\n".join(f"- {x['produk']} ({x['jenis_produk']}, {x['ukuran']})" for x in items)


def _catat_ditampilkan(ctx: dict, items: List[dict]) -> None:
    shown = list(ctx.get("shown_products") or [])
    for x in items:
        kunci = x["produk"].strip().lower()
        if kunci not in shown:
            shown.append(kunci)
    ctx["shown_products"] = shown


def _filter_belum_tampil(items: List[dict], ctx: dict) -> List[dict]:
    shown = set(ctx.get("shown_products") or [])
    return [x for x in items if x["produk"].strip().lower() not in shown]


def _cari_irisan_produk(
    concerns: List[str], jk: str, jp: Optional[str], hamil: bool
) -> Tuple[List[dict], Dict[str, Tuple[List[dict], bool]]]:
    per_masalah: Dict[str, Tuple[List[dict], bool]] = {}
    for c_item in concerns:
        per_masalah[c_item] = cari_produk(c_item, jk, jp, hamil, n=200)
    if not concerns:
        return [], per_masalah

    himpunan_nama = [
        {x["produk"].strip().lower() for x in per_masalah[c_item][0]}
        for c_item in concerns
    ]
    nama_irisan = set.intersection(*himpunan_nama) if himpunan_nama else set()
    irisan = [x for x in per_masalah[concerns[0]][0] if x["produk"].strip().lower() in nama_irisan]
    return irisan, per_masalah


def _jawab_produk(a: dict, sesi) -> str:
    ctx = _ambil_ctx(sesi)
    hamil = bool(sesi.profil.get("hamil_menyusui"))
    concerns: List[str] = list(a.get("concerns") or ([] if not a.get("concern") else [a["concern"]]))
    jk = a.get("jenis") or ""
    jp = a.get("jenis_produk")
    exclude_shown = bool(a.get("exclude_shown"))
    minta_pilihan = bool(a.get("minta_pilihan"))
    tanya_ada = bool(a.get("tanya_ada"))
    t = a["teks"]

    if not a["concern_disebut"] and not concerns and a["jenis_disebut"] and jp:
        semua = [x for x in muat_produk() if x["jenis_produk"] == jp]
        cocok = [x for x in semua if x["untuk_kulit"] == jk]
        if exclude_shown:
            cocok = _filter_belum_tampil(cocok, ctx)
            if not cocok:
                return f"Itu saja pilihan {jp} untuk kulit {jk} yang aku rekomendasikan sejauh ini."
        if not cocok:
            saran = (
                " Sebagai patokan aman, kamu bisa mencari sunscreen mineral (zinc oxide atau titanium dioxide), "
                "tanpa pewangi, dengan minimal SPF 30."
                if jp == "sunscreen" else ""
            )
            return f"Saat ini aku belum menemukan pilihan {jp} yang diformulasikan khusus untuk kulit {jk}.{saran}"
        _catat_ditampilkan(ctx, cocok[:10])
        return f"Berikut pilihan {jp} yang cocok untuk kulit {jk}:\n" + "\n".join(
            f"- {x['produk']} ({x['ukuran']})" for x in cocok[:10]
        )

    if not a["concern_disebut"] and not concerns and (a["jenis_disebut"] or cari(r"semua|banyak|apa (aja|saja)|daftar", t)):
        ps = [
            x for x in muat_produk()
            if (not a["jenis_disebut"] or x["untuk_kulit"] == a["jenis_disebut"])
            and (not jp or x["jenis_produk"] == jp)
            and not (hamil and any(r in (x["produk"] + x["tipe_bahan_aktif"]).lower() for r in RETINOID))
        ]
        if exclude_shown:
            ps = _filter_belum_tampil(ps, ctx)
        if ps:
            _catat_ditampilkan(ctx, ps[:20])
            return "Berikut beberapa pilihan produk yang bisa kamu pertimbangkan:\n" + _format_produk(ps[:20])
        return "Sejauh ini belum ada pilihan produk lain yang cocok dengan kriteriamu."

    if not concerns or concerns == ["mata panda"]:
        return (
            "Boleh tahu masalah kulit apa yang paling ingin kamu atasi dulu? "
            "Misalnya jerawat, flek hitam, pori besar, atau kulit kusam, supaya rekomendasiku lebih pas."
        )

    if len(concerns) >= 2:
        gabung_label = " sekaligus ".join(concerns)
        irisan, per_masalah = _cari_irisan_produk(concerns, jk, jp, hamil)
        if exclude_shown:
            irisan = _filter_belum_tampil(irisan, ctx)

        if irisan:
            _catat_ditampilkan(ctx, irisan[:8])
            if minta_pilihan:
                pilihan = irisan[0]
                return (
                    f"Untuk {gabung_label}, pilihan utamaku adalah {pilihan['produk']} "
                    f"({pilihan['jenis_produk']}, {pilihan['ukuran']}). "
                    "Tetap lakukan uji tempel dulu di area kecil sebelum dipakai rutin, ya."
                )
            awalan = (
                f"Ada! Ini pilihan produk yang cocok untuk {gabung_label}:\n"
                if tanya_ada else f"Ini pilihan produk yang cocok untuk {gabung_label}:\n"
            )
            return awalan + _format_produk(irisan[:8])

        if jp and not exclude_shown:
            irisan_semua, _ = _cari_irisan_produk(concerns, jk, None, hamil)
            if irisan_semua:
                _catat_ditampilkan(ctx, irisan_semua[:8])
                return (
                    f"Untuk kategori {jp}, saat ini belum ada satu produk yang sekaligus mengatasi {gabung_label}. "
                    "Namun ada pilihan dari kategori lain yang bisa kamu pertimbangkan:\n"
                    + _format_produk(irisan_semua[:8])
                )

        if minta_pilihan:
            saran_baris = []
            for c_item in concerns:
                daftar_c = per_masalah[c_item][0] or cari_produk(c_item, jk, None, hamil, n=8)[0]
                if daftar_c:
                    pilih = daftar_c[0]
                    _catat_ditampilkan(ctx, [pilih])
                    saran_baris.append(
                        f"- Untuk {c_item}: {pilih['produk']} ({pilih['jenis_produk']}, {pilih['ukuran']})"
                    )
            if saran_baris:
                return (
                    f"Saat ini belum ada satu produk tunggal yang bisa mengatasi {gabung_label} sekaligus, "
                    "jadi kamu bisa memisahkannya dengan dua pilihan utama ini:\n"
                    + "\n".join(saran_baris)
                    + "\n\nTips: kenalkan satu produk dulu, lakukan uji tempel, "
                    "dan hindari menumpuk bahan aktif kuat di waktu yang sama."
                )

        bagian: List[str] = []
        kategori_berubah = False
        for c_item in concerns:
            ps_c = list(per_masalah[c_item][0])
            if exclude_shown:
                ps_c = _filter_belum_tampil(ps_c, ctx)
                if not ps_c and jp:
                    alt_c = _filter_belum_tampil(cari_produk(c_item, jk, None, hamil, n=200)[0], ctx)
                    if alt_c:
                        ps_c = alt_c
                        kategori_berubah = True
            elif not ps_c and jp:
                ps_c = cari_produk(c_item, jk, None, hamil, n=8)[0]
                if ps_c:
                    kategori_berubah = True
            if ps_c:
                _catat_ditampilkan(ctx, ps_c[:8])
                bagian.append(f"Untuk {c_item}:\n{_format_produk(ps_c[:8])}")

        if exclude_shown and not bagian:
            return f"Untuk {gabung_label}, belum ada rekomendasi produk lain selain yang tadi sudah aku sebutkan."

        if exclude_shown:
            pembuka = (
                f"Untuk kategori {jp}, tidak ada pilihan tambahan lagi. "
                "Sebagai alternatif, ini opsi dari kategori lain yang belum aku sebutkan:"
                if kategori_berubah and jp
                else "Ini beberapa pilihan alternatif lain yang belum aku sebutkan:"
            )
        elif tanya_ada:
            pembuka = (
                f"Benar, saat ini memang belum ada satu produk tunggal yang sekaligus mengatasi {gabung_label}. "
                "Sebagai solusinya, kamu bisa memakai produk terpisah sesuai fokus masing-masing:"
            )
        elif jp and not kategori_berubah:
            pembuka = (
                f"Saat ini belum ada satu {jp} tunggal yang sekaligus mengatasi {gabung_label}, "
                f"jadi kamu bisa memilih {jp} terpisah sesuai fokusnya:"
            )
        else:
            pembuka = (
                f"Saat ini belum ada satu produk tunggal yang sekaligus mengatasi {gabung_label}. "
                "Sebagai solusinya, kamu bisa memisahkan perawatannya dengan pilihan berikut:"
            )
        tips_akhir = (
            "\n\nTips: kamu bisa menggunakannya secara bergantian (misalnya pagi dan malam atau selang-seling hari) "
            "dan tetap lakukan uji tempel terlebih dahulu."
            if not exclude_shown else ""
        )
        return pembuka + ("\n\n" + "\n\n".join(bagian) if bagian else "") + tips_akhir

    c = concerns[0]
    produk, cocok = cari_produk(c, jk, jp, hamil, n=200)
    kategori_lain = False
    if exclude_shown:
        produk = _filter_belum_tampil(produk, ctx)
        if not produk and jp:
            produk_alt, cocok_alt = cari_produk(c, jk, None, hamil, n=200)
            produk_alt = _filter_belum_tampil(produk_alt, ctx)
            if produk_alt:
                produk, cocok, kategori_lain = produk_alt, cocok_alt, True
        if not produk:
            return f"Untuk {c}, belum ada rekomendasi produk lain selain yang tadi sudah aku sebutkan."
    elif not produk and jp:
        produk, cocok = cari_produk(c, jk, None, hamil, n=200)
        if produk:
            kategori_lain = True

    if not produk:
        return TIDAK_ADA

    if minta_pilihan:
        pilih = produk[0]
        _catat_ditampilkan(ctx, [pilih])
        return (
            f"Untuk {c}, pilihan utamaku adalah {pilih['produk']} "
            f"({pilih['jenis_produk']}, {pilih['ukuran']}). "
            "Jangan lupa lakukan uji tempel dulu sebelum dipakai rutin, ya."
        )

    produk_tampil = produk[:8]
    _catat_ditampilkan(ctx, produk_tampil)
    if exclude_shown and kategori_lain and jp:
        judul = f"Untuk kategori {jp}, belum ada opsi lain untuk {c}. Sebagai alternatif dari kategori lain:"
    elif exclude_shown:
        judul = f"Ini beberapa pilihan lain untuk {c} yang bisa kamu coba:"
    elif kategori_lain and jp:
        judul = f"Belum ada {jp} khusus untuk {c}, tapi ini pilihan dari kategori lain yang bisa kamu pertimbangkan:"
    elif cocok:
        judul = f"Berikut rekomendasi produk untuk {c}:"
    else:
        judul = f"Belum ada yang diformulasikan khusus untuk kulit {jk}, tapi ini pilihan untuk {c} yang bisa dipertimbangkan:"
    return judul + "\n" + _format_produk(produk_tampil)


def susun(p: Pengetahuan, a: dict, sesi, retriever) -> str:
    """Menyusun jawaban lengkap yang rapi dan natural dari data pengetahuan."""
    ctx = _ambil_ctx(sesi)
    hamil = bool(sesi.profil.get("hamil_menyusui"))
    intent, pol, c, j, aspek, t = (a[k] for k in ("intent", "polarity", "concern", "jenis", "aspek", "teks"))
    c = c or "umum"
    label = "" if c == "umum" else f" untuk {c}"
    iritasi_aktif = bool(a.get("iritasi_aktif"))
    cenderung_kemerahan = bool(a.get("cenderung_kemerahan"))
    hasil: List[str] = []

    if hamil and cari(r"hamil|menyusui|bumil|busui", t) and cari(r"aman|boleh|skincare|bahan", t) and not a["concern_disebut"]:
        return _ambil_satu(p, "perawatan", aspek="hamil") or TIDAK_ADA

    if intent == "barrier":
        return _ambil_satu(p, "perawatan", aspek="barrier") or TIDAK_ADA
    if intent == "pemula":
        return _ambil_satu(p, "perawatan", aspek="pemula") or TIDAK_ADA
    if intent == "bahan_hindari":
        if j == "sensitif":
            isi = _ambil_satu(p, "perawatan", "umum", "sensitif", aspek="bahan")
            if isi:
                return "Untuk kulit sensitif, sebaiknya hindari bahan berikut:\n" + _daftar(isi, hamil)
        intent, pol = "perawatan", "avoid"

    if intent == "sumber":
        topik = a.get("topik_sumber") or ctx.get("last_topic")
        sumber_list, catatan_list = _cari_sumber_topik(p, topik, None if c == "umum" else c)
        if aspek == "alasan":
            if catatan_list:
                return "Ini penjelasan yang aku miliki terkait hal tersebut:\n" + "\n".join(f"- {x}" for x in catatan_list)
            return (
                "Saat ini aku belum punya rincian metodologi penelitian yang menjelaskan secara spesifik alasan tersebut. "
                "Untuk pendalaman lebih jauh, kamu bisa menelusuri literatur dermatologi langsung atau berdiskusi dengan dokter kulit."
            )
        nama_topik = {
            "tidur": "pola tidur dan kulit",
            "makan": "pola makan dan kulit",
            "bahan": "bahan aktif skincare",
            "perawatan": "perawatan kulit",
        }.get(topik or "", "topik tersebut")
        if sumber_list:
            balasan = f"Berikut rujukan ilmiah yang berkaitan dengan {nama_topik}:\n" + "\n".join(f"- {s}" for s in sumber_list)
            if catatan_list:
                balasan += "\n\nCatatan tambahan:\n" + "\n".join(f"- {x}" for x in catatan_list)
            return balasan
        if catatan_list:
            return (
                f"Saat ini aku belum memiliki daftar jurnal spesifik untuk {nama_topik}, "
                "namun ini catatan rujukan yang tersedia:\n" + "\n".join(f"- {x}" for x in catatan_list)
            )
        return f"Saat ini aku belum memiliki rujukan jurnal spesifik yang tercatat untuk {nama_topik}."

    if intent == "tidur":
        if aspek == "alasan":
            _, catatan_list = _cari_sumber_topik(p, "tidur", None if c == "umum" else c)
            if catatan_list:
                return "\n".join(catatan_list)
            return (
                "Saat ini aku belum punya penjelasan rinci mengenai metodologi penelitian di balik hal itu. "
                "Secara umum, bukti yang ada lebih mendukung peran tidur cukup dalam membantu pemulihan skin barrier "
                "dibanding menghilangkan bekas jerawat secara langsung."
            )
        if cari(r"(sering|kebanyakan|terlalu banyak|terlalu lama) tidur|tidur terus", t):
            return _ambil_satu(p, "tidur", aspek="kebanyakan") or TIDAK_ADA
        if cari(r"(boleh|aman|gapapa|gak apa).*begadang|begadang.*(boleh|aman|gapapa|gak apa)", t):
            dampak = _ambil_satu(p, "tidur", aspek="dampak") or ""
            return f"Sebaiknya tidak sering begadang. {dampak}".strip()
        if aspek == "durasi":
            kunci = (
                "durasi_remaja" if cari(r"remaja|\babg|pelajar|sekolah", t)
                else "durasi_anak" if cari(r"\banak\b", t)
                else "durasi"
            )
            return _ambil_satu(p, "tidur", aspek=kunci) or TIDAK_ADA
        if aspek == "jam_tidur":
            return _ambil_satu(p, "tidur", aspek="jam_tidur") or TIDAK_ADA
        if cari(r"bantal|seprai|posisi", t):
            return _ambil_satu(p, "tidur", aspek="posisi_bantal") or TIDAK_ADA
        if cari(r"susah|sulit|insomnia|(tidak|ga|gak) bisa tidur", t):
            return _ambil_satu(p, "tidur", aspek="susah_tidur") or TIDAK_ADA
        if cari(r"efek|dampak|akibat|pengaruh|kenapa|bikin|ngaruh|bisa (menyebabkan|memicu)", t):
            awal = "Bisa. " if cari(r"apakah|bisa (bikin|menyebabkan|memicu)", t) and not cari(r"^kenapa", t) else ""
            dampak = _ambil_satu(p, "tidur", c, aspek="dampak") or _ambil_satu(p, "tidur", "umum", aspek="dampak")
            return (awal + dampak) if dampak else TIDAK_ADA
        if pol != "avoid":
            b = p.ambil("tidur", c, polarity="help") or p.ambil("tidur", polarity="help")
            if b:
                hasil.append(f"Kebiasaan tidur yang bisa membantu{label}:\n{_daftar(b[0]['jawaban'], hamil)}")
        if pol != "help":
            b = p.ambil("tidur", c, polarity="avoid") or p.ambil("tidur", polarity="avoid")
            if b:
                hasil.append(f"Yang sebaiknya dihindari{label}:\n{_daftar(b[0]['jawaban'], hamil)}")

    elif intent == "makan":
        if aspek == "alasan":
            _, catatan_list = _cari_sumber_topik(p, "makan", None if c == "umum" else c)
            return "\n".join(catatan_list) if catatan_list else TIDAK_ADA
        items = [b for b in p.cocok_kata(t, "makan", c) if b["aspek"].startswith("item_")]
        items = items or [
            b for x in ("jerawat", "dehidrasi")
            for b in p.cocok_kata(t, "makan", x) if b["aspek"].startswith("item_")
        ]
        if items:
            awal = "Bisa, terutama pada sebagian orang:\n" if len(items) > 1 and cari(r"memicu|bikin|menyebabkan", t) else ""
            return awal + "\n".join(f"- {b['jawaban']}" for b in items[:3]) if awal else "\n".join(b["jawaban"] for b in items[:3])
        jk = j if c == "umum" and j in ("normal", "kering", "berminyak", "sensitif", "kombinasi") else "semua"
        untuk = f" untuk kulit {jk}" if jk != "semua" else label
        yang_disebut = [b for b in p.cocok_kata(t, "makan", c) if b["polarity"] in ("help", "avoid")]
        if cari(r"boleh|aman|bagus (ga|gak|nggak|tidak)|bikin|ngaruh", t) and cari(MAKAN.replace(r"\bmakan|makanan|", ""), t):
            if not yang_disebut:
                return TIDAK_ADA
            b = sorted(yang_disebut, key=lambda x: (x["concern"] != c, x["polarity"] != "avoid"))[0]
            awal = "Sebaiknya dibatasi." if b["polarity"] == "avoid" else "Boleh, termasuk yang baik untuk kulit."
            cs = (b.get("catatan_studi") or "").strip()
            return awal + (f" {cs}" if cs else "")
        catatan = ""
        for arah, judul in (("help", "Makanan yang baik untuk dicoba"), ("avoid", "Makanan yang sebaiknya dibatasi")):
            if pol and pol != arah:
                continue
            b = p.ambil("makan", c, jk, polarity=arah, aspek="makanan")
            if b:
                hasil.append(f"{judul}{untuk}:\n{_daftar(b[0]['jawaban'], hamil)}")
                catatan = catatan or (b[0].get("catatan_studi") or "").strip()
        if catatan:
            hasil.append(catatan)

    elif intent == "cek_jenis":
        return _ambil_satu(p, "perawatan", aspek="cek_jenis") or TIDAK_ADA

    elif intent == "perawatan":
        jk = j if j in ("normal", "kering", "berminyak", "sensitif", "kombinasi") else "semua"
        if a["jenis_disebut"] and not a["concern_disebut"]:
            c = "umum"
        if c == "mata panda":
            return _ambil_satu(p, "tidur", c, aspek="dampak") or TIDAK_ADA
        dasar = (c, "semua") if c != "umum" else ("umum", jk)
        nama = f"untuk {c}" if c != "umum" else (f"untuk kulit {jk}" if jk != "semua" else "dasar")
        if aspek == "pengertian" and c == "umum":
            return _ambil_satu(p, "perawatan", "umum", jk, aspek="penyebab" if cari(r"penyebab|kenapa", t) else "ciri") or TIDAK_ADA
        if aspek in ("pengertian", "waktu", "dokter"):
            return _ambil_satu(p, "perawatan", c, aspek=aspek) or TIDAK_ADA
        if aspek == "frekuensi":
            if c == "iritasi" or iritasi_aktif:
                return "Untuk sementara, hentikan dulu eksfoliasi dan bahan aktif sampai rasa perih, mengelupas, atau kemerahan mereda."
            return _ambil_satu(p, "perawatan", "umum", jk, aspek="frekuensi") or TIDAK_ADA
        if pol in ("help", "avoid"):
            b = p.ambil("perawatan", *dasar, polarity=pol)
            if b:
                judul = "Hal yang bisa membantu" if pol == "help" else "Hal yang sebaiknya dihindari"
                hasil.append(f"{judul} {nama}:\n{_daftar(b[0]['jawaban'], hamil)}")
        else:
            bahan_lama = set(ctx.get("last_bahan") or [])
            if c == "iritasi" and (bahan_lama & BAHAN_KERAS):
                nama_stop = [
                    "retinol" if x == "retinol" else "produk eksfoliasi (AHA/BHA)" if x in ("aha", "bha", "eksfoliasi") else x
                    for x in ("retinol", "eksfoliasi", "aha", "bha", "benzoyl") if x in bahan_lama
                ]
                nama_stop = list(dict.fromkeys(nama_stop))
                hasil.append(
                    f"Tunda dulu pemakaian {' dan '.join(nama_stop)} sampai rasa perih dan mengelupas benar-benar mereda."
                )

            waktu = [w for w in ("pagi", "malam") if cari(rf"\b{w}\b", t)] or ["pagi", "malam"]
            for w in waktu:
                b = p.ambil("perawatan", *dasar, aspek=w)
                if b:
                    hasil.append(f"Rutinitas {w} {nama}:\n{_daftar(b[0]['jawaban'], hamil)}")

            if c == "iritasi":
                hasil.append(
                    "Langkah tambahan agar kulit cepat tenang:\n"
                    "- Jangan digaruk atau mengelupas kulit secara paksa\n"
                    "- Hentikan sementara semua eksfoliasi dan bahan aktif keras\n"
                    "- Kompres sejuk bila terasa panas, lalu pakai pelembap penenang tanpa pewangi\n"
                    "- Konsultasikan ke dokter kulit jika makin bengkak, bernanah, atau tidak membaik dalam beberapa hari"
                )
            else:
                f = _ambil_satu(p, "perawatan", "umum", jk, aspek="frekuensi")
                if f:
                    if jk == "sensitif" and cenderung_kemerahan:
                        hasil.append(
                            f"Frekuensi: {f} Karena kulitmu mudah kemerahan, tunda eksfoliasi dulu sampai kulit benar-benar tenang."
                        )
                    else:
                        hasil.append(f"Frekuensi: {f}.")
                if c != "umum" and jk != "semua":
                    tips = _ambil_satu(p, "perawatan", "umum", jk, aspek="tips")
                    if tips:
                        hasil.append(f"Tips tambahan untuk kulit {jk}:\n{_daftar(tips, hamil)}")

    elif intent == "info_bahan":
        bahan_q: List[str] = list(a.get("bahan") or [])
        if hamil and (cari(r"retin|hydroquinone", t) or "retinol" in bahan_q):
            return _ambil_satu(p, "perawatan", aspek="hamil") or TIDAK_ADA
        rows = [b for b in p.cocok_kata(t, "perawatan", "umum") if b["aspek"].startswith("bahan_")]
        if not rows and bahan_q:
            rows = [
                b for b in p.baris
                if b["kategori"] == "perawatan" and b["aspek"].startswith("bahan_")
                and any(x in b["aspek"].lower() or x in b.get("kata_kunci", "").lower() for x in bahan_q)
            ]

        punya_keras = bool(set(bahan_q) & BAHAN_KERAS)
        if punya_keras and (c == "iritasi" or iritasi_aktif):
            nama_b = ", ".join(bahan_q)
            return (
                f"Sebaiknya tunda dulu pemakaian {nama_b} sampai iritasi, perih, atau kemerahan benar-benar mereda.\n\n"
                "Untuk sementara, fokus dulu pada:\n"
                "- Pembersih wajah yang lembut\n"
                "- Pelembap tanpa pewangi\n"
                "- Tabir surya minimal SPF 30 di pagi hari"
            )

        if punya_keras and (j == "sensitif" or cenderung_kemerahan):
            info_csv = rows[0]["jawaban"] if rows else ""
            sifat = "sensitif dan mudah kemerahan" if cenderung_kemerahan else "sensitif"
            bagian = [f"Boleh, tapi perlu sangat hati-hati karena kulitmu {sifat}."]
            if info_csv:
                bagian.append(info_csv)
            bagian.append(
                "Agar tetap aman saat baru mencoba:\n"
                "- Mulai 1 kali seminggu dulu dengan konsentrasi rendah\n"
                "- Gunakan teknik sandwich (pelembap, bahan aktif, lalu pelembap)\n"
                "- Lakukan uji tempel terlebih dahulu\n"
                "- Hentikan sementara bila muncul perih atau mengelupas"
            )
            return "\n\n".join(bagian)

        hasil = [b["jawaban"] for b in rows[:2]] or [TIDAK_ADA]

    elif intent == "cek_bahan":
        ada: Set[str] = set(a.get("bahan") or _ekstrak_bahan(t))
        ada_cek = set(ada)
        if "eksfoliasi" in ada_cek:
            ada_cek.update({"aha", "bha"})
        if cari(r"\bbeda", t) and {"aha", "bha"} <= ada_cek:
            return _ambil_satu(p, "perawatan", aspek="beda_asam") or TIDAK_ADA
        if hamil:
            return _ambil_satu(p, "perawatan", aspek="hamil") or TIDAK_ADA

        kena = [
            b for b in p.ambil("perawatan", aspek="kombinasi")
            if (kunci := {k.strip().lower() for k in b.get("kata_kunci", "").split("+") if k.strip()})
            and kunci <= ada_cek
        ]

        if a.get("tanya_waktu"):
            info_waktu: List[str] = []
            if "retinol" in ada:
                frek_ret = "1 kali seminggu dulu" if j == "sensitif" else "1-3 kali seminggu dulu"
                info_waktu.append(
                    f"- Retinol: malam hari saja (mulai {frek_ret}), lalu wajib tabir surya minimal SPF 30 keesokan paginya"
                )
            if "vitamin c" in ada:
                info_waktu.append("- Vitamin C: pagi hari sebelum pelembap dan tabir surya")
            if ada & {"aha", "bha", "eksfoliasi"} and "retinol" not in ada:
                info_waktu.append("- Eksfoliator (AHA/BHA): malam hari, cukup 1-2 kali seminggu dulu")
            if info_waktu:
                hasil.append("Waktu pakai yang dianjurkan:\n" + "\n".join(info_waktu))

        if len(ada_cek - {"eksfoliasi"}) >= 4 or (cari(r"jadwal|membagi|pagi.*malam", t) and len(ada_cek - {"eksfoliasi"}) >= 3):
            pagi = [
                x for x, k in (("Cleanser", None), ("Niacinamide", "niacinamide"), ("Vitamin C", "vitamin c"),
                               ("Pelembap", None), ("Tabir surya", None))
                if k is None or k in ada_cek
            ]
            malam = [
                x for x, k in (("Cleanser lembut", None), ("Niacinamide", "niacinamide"),
                               ("Retinol (1-3 malam seminggu)" if j != "sensitif" else "Retinol (1 malam seminggu)", "retinol"),
                               ("Pelembap", None))
                if k is None or k in ada_cek
            ]
            awal = (
                "Hindari menumpuk retinol bersamaan dengan vitamin C atau AHA/BHA."
                if "retinol" in ada_cek else "Pisahkan bahan aktif antara pagi dan malam agar lebih aman."
            )
            hasil += [awal, "Rutinitas pagi:\n" + _daftar(";".join(pagi), hamil), "Rutinitas malam:\n" + _daftar(";".join(malam), hamil)]
            if "bha" in ada_cek and "eksfoliasi" not in ada:
                hasil.append("Cleanser salicylic acid cukup sekali sehari dulu; kurangi frekuensinya bila kulit terasa perih.")
        elif kena:
            jawaban_kombi = list(dict.fromkeys(b["jawaban"] for b in kena))
            if "retinol" in ada and (ada & {"eksfoliasi", "aha", "bha"}):
                if not any(cari(r"tidak|jangan|pisah|hindari", x) for x in jawaban_kombi):
                    jawaban_kombi.insert(0, "Tidak disarankan digabung langsung di malam yang sama.")
            hasil += jawaban_kombi
        elif "retinol" in ada and (ada & {"eksfoliasi", "aha", "bha"}):
            hasil.append(
                "Tidak disarankan digabung langsung di malam yang sama karena bisa meningkatkan risiko iritasi, perih, "
                "dan kulit mengelupas. Sebaiknya pakai di malam yang berbeda (beri jeda beberapa hari), "
                "atau tunda eksfoliasi dulu selama kulit masih beradaptasi dengan retinol."
            )
        else:
            daftar_alat = sorted(ada_cek - {"eksfoliasi"})
            temuan = alat_cek_bahan(Konteks(sesi, retriever), daftar_alat)
            teks_alat = re.sub(r"\s*\[S\d+\]\s*", " ", temuan)
            teks_alat = re.sub(
                r"\bDataset\s+tidak\s+punya\s+aturan\s+untuk\b",
                "Aku belum punya info kombinasi khusus untuk",
                teks_alat,
                flags=re.I,
            )
            hasil.append(bersihkan(teks_alat))

        if (j == "sensitif" or cenderung_kemerahan) and "retinol" in ada and (ada & {"eksfoliasi", "aha", "bha"}):
            sifat = "sensitif dan mudah kemerahan" if cenderung_kemerahan else "sensitif"
            hasil.append(
                f"Karena kulitmu {sifat}, hindari memakai retinol dan eksfoliasi di malam berurutan; "
                "hentikan salah satu bila muncul perih atau mengelupas."
            )

    elif intent == "bahan":
        if not a["concern"] or a["concern"] == "mata panda":
            return (
                "Boleh tahu masalah kulit apa yang ingin kamu atasi? "
                "Misalnya jerawat, flek hitam, pori besar, atau kulit kusam."
            )
        jk = j or ""
        bahan = cari_bahan(jk, c, None, hamil)
        if not bahan:
            return TIDAK_ADA
        hasil = [
            f"Bahan aktif yang cocok{label}:\n" + "\n".join(f"- {x}" for x in bahan),
            "Saran aman: lakukan uji tempel dulu di area kecil sebelum dipakai rutin, ya.",
        ]

    elif intent == "produk":
        return _jawab_produk(a, sesi)

    elif intent == "scan":
        scan = sesi.scan
        if not scan or not (scan.masalah or scan.jenis_kulit):
            return "Aku belum menerima hasil scan wajahmu. Coba lakukan scan dulu supaya aku bisa bantu lebih akurat, ya."
        nama = [(petakan(m.label) or m.label).lower() for m in scan.masalah]
        awal = f"Dari hasil scan, kemungkinan yang terdeteksi adalah {', '.join(nama) or 'tidak ada masalah khusus'}"
        awal += f" dengan jenis kulit {scan.jenis_kulit}." if scan.jenis_kulit else "."
        hasil = [
            awal,
            "Ini merupakan perkiraan dari scan, bukan diagnosis medis. Kamu mau bahas rutinitas perawatannya, pola makan, atau pola tidurnya dulu?",
        ]

    if hamil and intent in ("perawatan", "bahan", "produk"):
        hasil.append("Karena kamu sedang hamil atau menyusui, sebaiknya konsultasikan dulu ke dokter sebelum memakai bahan aktif apa pun.")
    return bersihkan("\n\n".join(hasil)) if hasil else TIDAK_ADA


def gabungan(p: Pengetahuan, a: dict, sesi, retriever) -> str:
    """Satu pesan bisa meminta beberapa hal sekaligus (bahan, rutinitas, makanan)."""
    if a["intent"] in ("cek_bahan", "sumber"):
        return susun(p, a, sesi, retriever)
    t = a["teks"]
    minta = []
    if cari(r"\bbahan aktif\b|rekomendasi(kan)? bahan", t):
        minta.append("bahan")
    if cari(r"rutinitas|urutan (skincare|perawatan)", t):
        minta.append("perawatan")
    if cari(r"makanan", t):
        minta.append("makan")
    if len(minta) < 2:
        return susun(p, a, sesi, retriever)
    bagian = []
    for i in minta:
        pol = "avoid" if i == "makan" and cari(r"batasi|hindari|pantang", t) else None
        bagian.append(susun(p, {**a, "intent": i, "polarity": pol, "aspek": None}, sesi, retriever))
    return bersihkan("\n\n".join(bagian))


def jawab_ciri(p: Pengetahuan, t: str, sesi) -> Optional[str]:
    """Ciri satu, beberapa, atau semua jenis dan masalah kulit."""
    if not cari(r"\bciri|tanda[- ]tanda|\btanda\b", t) or cari(r"dokter|bahaya", t):
        return None
    masalah, sisa = [], t
    for n, pola in MASALAH:
        if n != "mata panda" and cari(pola, sisa):
            masalah.append(n)
            sisa = re.sub(pola, " ", sisa)
    jenis = [n for n, pola in JENIS if cari(pola, sisa) or cari(rf"\b{n}\b", sisa)]
    semua = cari(r"semua|seluruh|apa (aja|saja)|setiap|masing|\bdll\b", t)
    if semua or (not masalah and not jenis and cari(r"jenis|masalah", t)):
        if cari(r"jenis", t) or not cari(r"masalah", t):
            jenis = jenis or [n for n, _ in JENIS]
        if cari(r"masalah", t) or not cari(r"jenis", t):
            masalah = masalah or [n for n, _ in MASALAH if n != "mata panda"]
    if not masalah and not jenis:
        if not cari(r"kulit(ku| saya| aku)|nya\b", t):
            return None
        sebelum = (sesi.aktif or {}).get("concern")
        if sebelum:
            masalah = [sebelum]
        elif sesi.profil.get("jenis_kulit"):
            jenis = [sesi.profil["jenis_kulit"]]
        elif sesi.scan and sesi.scan.jenis_kulit:
            jenis = [sesi.scan.jenis_kulit.lower()]
    baris = []
    for j in jenis:
        baris += [b["jawaban"] for b in p.ambil("perawatan", "umum", j, aspek="ciri")]
    for m in masalah:
        baris += [f"{m.capitalize()}: {b['jawaban']}." for b in p.ambil("perawatan", m, aspek="ciri")]
    if len(masalah) == 1:
        sesi.aktif = {"intent": "perawatan", "polarity": None, "concern": masalah[0]}
        ctx = _ambil_ctx(sesi)
        ctx["last_intent"] = "perawatan"
        ctx["last_concerns"] = [masalah[0]]
    return bersihkan("\n\n".join(baris)) or None


def jawab_umum(t: str, data_dir: Path = DATA) -> Optional[str]:
    """Tanya jawab sehari-hari dari tanya_jawab.csv. Pertanyaan majemuk, kehamilan, sumber, dan lanjutan diteruskan."""
    if cari(
        r"hamil|menyusui|bumil|busui|produk|rutinitas|makanan apa|hindari|pola (tidur|makan)|"
        r"jurnal|sumber|referensi|literatur|bukti kuat|kenapa belum|"
        r"selain itu|rekomendasi|sekaligus|retinol|eksfolia|perih|mengelupas",
        t,
    ):
        return None
    cocok = [b["jawaban"] for b in db.baris("tanya_jawab.csv", data_dir) if cari(b["pola"], t)]
    return bersihkan("\n\n".join(cocok[:3])) or None


def daftar_produk(t: str, jenis: Optional[str]) -> str:
    """Katalog internal untuk konteks LLM; hanya dari produk.csv."""
    ps = muat_produk()
    cocok = [x for x in ps if x["untuk_kulit"] == jenis] if jenis else []
    return "\n".join(
        f"- {x['produk']} | {x['jenis_produk']} | kulit {x['untuk_kulit']} | {x['masalah_kulit']} | "
        f"{x['tipe_bahan_aktif']} | {x['ukuran']}"
        for x in (cocok or ps)
    )


def bersihkan(teks: str) -> str:
    """Buang penanda sumber, label internal, kata sistem, dan rapikan format tanpa merusak baris baru."""
    teks = re.sub(r"\s*\[S\d+(?:\s*,\s*S\d+)*\]", "", teks)
    teks = re.sub(r"\[\s*(alat|mode|perlu dokter)\b[^\]]*\]", "", teks, flags=re.I)
    teks = re.sub(r"\*\*|^#+\s*", "", teks, flags=re.M)
    teks = re.sub(r"[ \t]+(?:di|dalam|dari)[ \t]+katalog(?:[ \t]+(?:kami|ini|saat[ \t]+ini))?\b", "", teks, flags=re.I)
    teks = re.sub(r"\bsesuai[ \t]+katalog\b", "sesuai pilihan yang tersedia", teks, flags=re.I)
    teks = re.sub(r"\bkatalog[ \t]+produk\b", "pilihan produk", teks, flags=re.I)
    teks = re.sub(r"\bkatalog\b", "daftar pilihan", teks, flags=re.I)
    teks = re.sub(r"[ \t]+([,.;:?!])", r"\1", teks)
    teks = re.sub(r"[ \t]{2,}", " ", teks)
    teks = re.sub(r"\n{3,}", "\n\n", teks)
    return teks.strip()