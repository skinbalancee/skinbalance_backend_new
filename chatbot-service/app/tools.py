from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Set

from .bahan import CONCERN_KODE, cari_bahan
from .produk import cari_produk
from .scan_mapping import keyakinan, normalisasi, petakan


@dataclass
class Konteks:
    """Keadaan satu pertanyaan: sesi pengguna + alat bantu yang dibagikan ke semua alat."""

    sesi: Any
    retriever: Any
    sumber_dipakai: Set[int] = field(default_factory=set)
    alat_dipakai: List[str] = field(default_factory=list)
    perlu_dokter: bool = False

    def tandai(self, *ids: int) -> None:
        self.sumber_dipakai.update(ids)


# --------------------------------------------------------------------------- tanda bahaya
TANDA_BAHAYA = ["nanah", "bernanah", "berdarah", "demam", "bengkak", "nyeri hebat", "sangat nyeri", "kista",
                "menyebar", "infeksi", "tidak membaik", "tidak sembuh", "makin parah", "semakin parah",
                "sesak", "gatal hebat", "melepuh", "luka terbuka", "bengkak di wajah"]


def deteksi_tanda_bahaya(teks: str) -> List[str]:
    t = (teks or "").lower()
    return [x for x in TANDA_BAHAYA if x in t]


# --------------------------------------------------------------------------- alat
JENIS_KULIT = {"berminyak": "Berminyak", "oily": "Berminyak", "normal": "Normal", "kombinasi": "Kombinasi",
               "combination": "Kombinasi", "sensitif": "Sensitif", "sensitive": "Sensitif",
               "kering": "Kering", "dry": "Kering"}


def passage_jenis_kulit(ctx: Konteks, label: str) -> List[dict]:
    """Passage yang memuat ciri dan tips untuk satu jenis kulit (mis. 'Kering:')."""
    kata = re.findall(r"[a-z]+", str(label).lower())
    nama = next((JENIS_KULIT[k] for k in kata if k in JENIS_KULIT), None)
    if not nama:
        return []
    return [p for p in ctx.retriever.by_topik("Jenis kulit", k=50) if f"{nama}:" in p["teks"]]


def alat_lihat_hasil_scan(ctx: Konteks) -> str:
    scan = ctx.sesi.scan
    if not scan or (not scan.masalah and not scan.jenis_kulit):
        return "Tidak ada hasil scan pada sesi ini. Jika pengguna bertanya soal hasil scan, minta ia melakukan scan wajah dulu."
    baris = []
    if scan.jenis_kulit:
        baris.append(f"Jenis kulit (dari scan): {scan.jenis_kulit}")
    for m in scan.masalah:
        topik = petakan(m.label)
        cakupan = f"topik dataset: {topik}" if topik else "TIDAK tercakup di dataset"
        tingkat = f", tingkat: {m.tingkat}" if m.tingkat else ""
        baris.append(f"- {m.label} (keyakinan: {keyakinan(m.skor)}{tingkat}; {cakupan})")
    baris.append("Hasil scan adalah perkiraan model, bukan diagnosis.")
    return "\n".join(baris)


def alat_jelaskan_masalah(ctx: Konteks, label: str) -> str:
    topik = petakan(str(label))
    if not topik:
        return (f"Label '{label}' TIDAK tercakup di dataset. Katakan terus terang bahwa informasinya belum ada di sumber, "
                "dan sarankan konsultasi ke dokter kulit.")
    ps = passage_jenis_kulit(ctx, label) or ctx.retriever.by_topik(topik, k=2)
    if not ps:
        return f"Topik '{topik}' tidak punya passage di dataset."
    out = []
    for p in ps:
        ctx.tandai(p["id"])
        out.append(f"[S{p['id']}] ({p['topik']}, {p['sumber']}) {p['teks']}")
    return "\n".join(out)


def alat_cari_pengetahuan(ctx: Konteks, query: str, k: int = 3) -> str:
    hasil = ctx.retriever.retrieve(str(query), k=max(1, min(int(k), 5)))
    if not hasil:
        return "TIDAK ADA hasil yang cocok di dataset untuk kata kunci ini."
    out = []
    for _, p in hasil:
        ctx.tandai(p["id"])
        out.append(f"[S{p['id']}] ({p['topik']}, {p['sumber']}) {p['teks']}")
    return "\n".join(out)


ALIAS = {
    "retinol": ["retinol", "retinoid", "retinal"],
    "vitamin c": ["vitamin c", "vit c", "vit. c", "ascorbic", "askorbat"],
    "aha": ["aha", "alpha hydroxy", "glycolic", "lactic", "laktat"],
    "bha": ["bha", "salicylic", "salisilat"],
    "niacinamide": ["niacinamide"],
    "ferulic acid": ["ferulic"],
}


def _normal(b: str) -> str:
    b = b.lower()
    for nama, alias in ALIAS.items():
        if any(a in b for a in alias):
            return nama
    return b


def _ke_bool(v: Any) -> bool:
    if isinstance(v, str):
        return v.strip().lower() in {"ya", "true", "iya", "yes", "1"}
    return bool(v)


def alat_cek_bahan(ctx: Konteks, bahan: Any, hamil_menyusui: Any = False) -> str:
    if isinstance(bahan, str):
        bahan = [x.strip() for x in re.split(r"[,+&]| dan ", bahan) if x.strip()]
    hamil = _ke_bool(hamil_menyusui) or _ke_bool(ctx.sesi.profil.get("hamil_menyusui", False))
    norm = [_normal(str(b)) for b in bahan]
    s = set(norm)
    temuan = []
    if "retinol" in s:
        ctx.tandai(18)
        temuan.append("[S18] Retinol tidak untuk ibu hamil dan menyusui." if hamil else
                      "[S18] Retinol: di awal dipakai malam hari 1 sampai 3 kali seminggu; bisa membuat kulit kering, "
                      "mengelupas, dan lebih sensitif terhadap matahari.")
    if hamil and "retinol" not in s:
        temuan.append("Pengguna hamil/menyusui: untuk bahan selain retinol, dataset tidak memuat aturan khusus. "
                      "Sarankan konsultasi dokter.")
    menumpuk = s & {"retinol", "vitamin c", "aha", "bha"}
    if len(menumpuk) >= 3:
        ctx.tandai(16)
        temuan.append("[S16] Jangan menumpuk retinol, vitamin C, dan AHA/BHA sekaligus.")
    if {"retinol", "niacinamide"} <= s:
        ctx.tandai(17)
        temuan.append("[S17] Retinol dengan niacinamide termasuk pasangan yang cocok dikombinasikan.")
    if {"vitamin c", "ferulic acid"} <= s:
        ctx.tandai(17)
        temuan.append("[S17] Vitamin C dengan ferulic acid termasuk pasangan yang cocok.")
    if {"retinol", "vitamin c"} <= s and len(menumpuk) < 3:
        ctx.tandai(16)
        temuan.append("[S16] Dataset hanya memperingatkan penumpukan retinol, vitamin C, dan AHA/BHA sekaligus (tiganya). "
                      "Untuk dua bahan tidak ada larangan eksplisit di dataset; mulai dari konsentrasi rendah.")
    if s & {"retinol", "vitamin c", "aha", "bha", "niacinamide"}:
        ctx.tandai(16, 17)
        temuan.append("[S16] Mulailah dari konsentrasi rendah. [S17] Salah kombinasi bisa menyebabkan kering, iritasi, dan breakout.")
    tak_dikenal = [b for b in norm if b not in ALIAS]
    if tak_dikenal:
        temuan.append("Dataset tidak punya aturan untuk: " + ", ".join(tak_dikenal) + ".")
    return "\n".join(temuan) or "Tidak ada temuan."


def alat_rencana_rutinitas(ctx: Konteks, jenis_kulit: str = "", masalah: Any = None) -> str:
    if isinstance(masalah, str):
        masalah = [masalah]
    masalah = masalah or []
    jenis_kulit = jenis_kulit or ctx.sesi.profil.get("jenis_kulit") or (ctx.sesi.scan.jenis_kulit if ctx.sesi.scan else "") or ""
    ctx.tandai(1, 19)
    out = ["KERANGKA DASAR [S1]: tiga pilar perawatan: pembersih, pelembap, tabir surya.",
           "Pagi: pembersih, pelembap, tabir surya. Malam: pembersih, pelembap (kerangka umum dari tiga pilar).",
           "Pilih pembersih dan pelembap sesuai jenis kulit, pilih produk non-komedogenik, hindari alkohol, SLS, dan scrub abrasif [S1].",
           "Tabir surya: SPF untuk UVB, PA untuk UVA, oleskan ulang tiap 2 jam [S19]."]
    if jenis_kulit:
        ps_jenis = passage_jenis_kulit(ctx, jenis_kulit) or [
            p for _, p in ctx.retriever.retrieve(f"jenis kulit {jenis_kulit} tips perawatan", k=1)]
        for p in ps_jenis:
            ctx.tandai(p["id"])
            out.append(f"JENIS KULIT '{jenis_kulit}' [S{p['id']}]: {p['teks']}")
    for m in masalah:
        topik = petakan(str(m))
        ps = ctx.retriever.by_topik(topik, k=1) if topik else []
        if not ps:
            hasil = ctx.retriever.retrieve(str(m), k=1)
            ps = [p for _, p in hasil]
        if not ps:
            out.append(f"MASALAH '{m}': tidak tercakup di dataset.")
        for p in ps:
            ctx.tandai(p["id"])
            out.append(f"MASALAH '{m}' [S{p['id']}]: {p['teks']}")
    return "\n".join(out)


def alat_rekomendasi_bahan(ctx: Konteks, masalah: Any = None, jenis_kulit: str = "", umur: Any = None) -> str:
    scan = ctx.sesi.scan
    if isinstance(masalah, str):
        masalah = [masalah]
    masalah = masalah or ([m.label for m in scan.masalah] if scan else [])
    jenis_kulit = jenis_kulit or ctx.sesi.profil.get("jenis_kulit") or (scan.jenis_kulit if scan else "") or ""
    hamil = _ke_bool(ctx.sesi.profil.get("hamil_menyusui", False))
    angka = re.search(r"\d+", str(umur or ""))
    out = []
    for m in masalah:
        nama = normalisasi(str(m))
        if nama not in CONCERN_KODE:
            nama = (petakan(str(m)) or "").lower()
        bahan = cari_bahan(jenis_kulit, nama, int(angka.group()) if angka else None, hamil)
        out.append(f"{m}: {', '.join(bahan)}" if bahan else f"{m}: tidak ada di data bahan aktif.")
    if not out:
        return "Belum ada masalah kulit. Tanyakan keluhan pengguna atau minta ia melakukan scan."
    catatan = ("Sumber: data internal SkinBalance (tanpa penanda [S]), belum ditinjau dokter. "
               "Jangan sebut angka konsentrasi. Sarankan uji tempel dan konsultasi dokter.")
    if hamil:
        catatan += " Pengguna hamil/menyusui: retinoid sudah dibuang, tetapi bahan lain pun wajib ditanyakan ke dokter."
    return "BAHAN YANG DISARANKAN\n" + "\n".join(out) + "\n" + catatan


def alat_rekomendasi_produk(ctx: Konteks, masalah: Any = None, jenis_kulit: str = "", jenis_produk: str = "") -> str:
    scan = ctx.sesi.scan
    if isinstance(masalah, str):
        masalah = [masalah]
    masalah = masalah or ([m.label for m in scan.masalah] if scan else [])
    jenis_kulit = jenis_kulit or ctx.sesi.profil.get("jenis_kulit") or (scan.jenis_kulit if scan else "") or ""
    hamil = _ke_bool(ctx.sesi.profil.get("hamil_menyusui", False))
    out = []
    for m in masalah:
        nama = normalisasi(str(m))
        if nama not in CONCERN_KODE:
            nama = (petakan(str(m)) or "").lower()
        ps, cocok = cari_produk(nama, jenis_kulit, jenis_produk or None, hamil)
        if not ps:
            out.append(f"{m}: tidak ada produk di data.")
            continue
        if not cocok:
            out.append(f"{m}: TIDAK ADA produk khusus kulit {jenis_kulit}; yang di bawah untuk jenis kulit lain, wajib disampaikan.")
        out += [f"{m} -> {p['produk']} | {p['jenis_produk']} | untuk kulit {p['untuk_kulit']} | "
                f"bahan utama {p['tipe_bahan_aktif']} | {p['ukuran']}" for p in ps]
    if not out:
        return "Belum ada masalah kulit. Tanyakan keluhan pengguna atau minta ia melakukan scan."
    catatan = ("Sumber: katalog produk internal (tanpa penanda [S]). Sebut HANYA produk di daftar ini. "
               "Harga, tautan, dan izin BPOM tidak tersedia. Sarankan uji tempel.")
    if hamil:
        catatan += " Pengguna hamil/menyusui: wajib tanya dokter sebelum memakai produk apa pun."
    return "PRODUK\n" + "\n".join(out) + "\n" + catatan


def alat_cek_dokter(ctx: Konteks, gejala: str) -> str:
    cocok = deteksi_tanda_bahaya(str(gejala))
    if cocok:
        ctx.perlu_dokter = True
        return ("PERLU KE DOKTER: terdeteksi tanda: " + ", ".join(cocok) +
                ". Sarankan pengguna segera periksa ke dokter; jangan beri saran pengobatan sendiri. (aturan pengaman)")
    ctx.tandai(5)
    return ("Tidak ada tanda bahaya yang terdeteksi dari teks. [S5] Tetap temui dokter spesialis kulit bila keluhan tidak membaik. "
            "Perawatan lanjutan untuk bekas jerawat dan flek hitam dilakukan dengan arahan dokter [S10][S11].")


KUNCI_PROFIL = {"jenis_kulit", "masalah", "hamil_menyusui", "kulit_sensitif"}


def alat_simpan_profil(ctx: Konteks, kunci: str, nilai: Any) -> str:
    if kunci not in KUNCI_PROFIL:
        return f"Kunci tidak dikenal. Pilihan: {sorted(KUNCI_PROFIL)}"
    profil = ctx.sesi.profil
    if kunci == "masalah":
        daftar = profil.setdefault("masalah", [])
        for n in (nilai if isinstance(nilai, list) else [nilai]):
            if str(n) not in daftar:
                daftar.append(str(n))
    elif kunci in {"hamil_menyusui", "kulit_sensitif"}:
        profil[kunci] = _ke_bool(nilai)
    else:
        profil[kunci] = str(nilai)[:30]
    return f"Profil tersimpan: {json.dumps(profil, ensure_ascii=False)}"


TOOLS: Dict[str, Callable[..., str]] = {
    "lihat_hasil_scan": alat_lihat_hasil_scan,
    "jelaskan_masalah": alat_jelaskan_masalah,
    "cari_pengetahuan": alat_cari_pengetahuan,
    "cek_bahan": alat_cek_bahan,
    "rekomendasi_bahan": alat_rekomendasi_bahan,
    "rekomendasi_produk": alat_rekomendasi_produk,
    "rencana_rutinitas": alat_rencana_rutinitas,
    "cek_dokter": alat_cek_dokter,
    "simpan_profil": alat_simpan_profil,
}

DESKRIPSI_ALAT = """- lihat_hasil_scan {}: tampilkan hasil scan wajah pengguna (label, keyakinan, apakah tercakup di dataset).
- jelaskan_masalah {"label": "acne"}: ambil penjelasan dari dataset untuk satu label masalah dari hasil scan.
- cari_pengetahuan {"query": "kata kunci", "k": 3}: cari teks di dataset 13 sumber (untuk pertanyaan umum).
- cek_bahan {"bahan": ["retinol", "vitamin c"], "hamil_menyusui": false}: periksa kombinasi bahan aktif dan keamanannya.
- rekomendasi_bahan {"masalah": ["jerawat"], "jenis_kulit": "berminyak", "umur": 20}: pakai untuk pertanyaan bahan apa yang cocok; isian boleh dikosongkan agar diambil dari hasil scan.
- rekomendasi_produk {"masalah": ["jerawat"], "jenis_kulit": "berminyak", "jenis_produk": "serum"}: pakai HANYA bila pengguna menanyakan produk; isian boleh dikosongkan. jenis_produk: moisturizer, toner, serum, facial wash, eksfoliator, cleanser, sunscreen.
- rencana_rutinitas {"jenis_kulit": "berminyak", "masalah": ["jerawat"]}: susun kerangka rutinitas pagi dan malam.
- cek_dokter {"gejala": "teks gejala"}: periksa tanda bahaya yang perlu ke dokter.
- simpan_profil {"kunci": "jenis_kulit|masalah|hamil_menyusui|kulit_sensitif", "nilai": "..."}: ingat info pengguna."""
