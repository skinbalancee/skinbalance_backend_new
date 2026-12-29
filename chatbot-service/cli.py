"""Chat lewat terminal untuk mencoba chatbot tanpa aplikasi.

    python cli.py                      # tanpa hasil scan
    python cli.py --scan scan_contoh.json
"""
import argparse
import json

from app.agent import Agen
from app.config import load_settings
from app.dataset import muat_passages, muat_sumber
from app.llm import buat_llm
from app.retriever import Retriever
from app.schemas import ScanResult
from app.sessions import SessionStore


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", help="berkas JSON hasil scan")
    args = ap.parse_args()

    st = load_settings()
    sumber = muat_sumber(st.data_dir)
    passages, mode = muat_passages(st.data_dir, sumber)
    llm = buat_llm(st)
    agen = Agen(llm, Retriever(passages), sumber, st.max_steps)
    store = SessionStore()
    rooms = store.daftar_room("cli")
    sesi = store.ambil(rooms[0]["session_id"] if rooms else None, "cli")  # lanjutkan room terakhir
    if args.scan:
        sesi.scan = ScanResult(**json.load(open(args.scan, encoding="utf-8")))
        print("Hasil scan dimuat:", [m.label for m in sesi.scan.masalah])
    print(f"Dataset: {mode} | LLM: {'aktif' if llm else 'TIDAK aktif (mode terbatas)'}")
    print("Ketik pertanyaan. Perintah: 'profil', 'baru' (room baru), 'hapus' (hapus room), 'keluar'.\n")
    for p in store.pesan(sesi.id, "cli") or []:
        print(f"Anda: {p['pertanyaan']}\nSkinBalance: {p['jawaban']}\n")
    while True:
        q = input("Anda: ").strip()
        if not q:
            continue
        if q.lower() in {"keluar", "exit", "quit"}:
            break
        if q.lower() == "profil":
            print(sesi.profil or "(kosong)")
            continue
        if q.lower() in {"baru", "hapus"}:
            if q.lower() == "hapus":
                store.hapus(sesi.id, "cli")
            sesi = store.ambil(None, "cli")
            print("Room baru dimulai.\n")
            continue
        h = agen.jalankan(sesi, q)
        store.simpan(sesi, q, h.jawaban)
        print(f"SkinBalance: {h.jawaban}\n")


if __name__ == "__main__":
    main()
