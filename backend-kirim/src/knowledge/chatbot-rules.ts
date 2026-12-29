import { formatTanggal } from '../common/date.util.js';
import type { IngredientView } from './select-ingredients.js';
import { PROBLEM_DESCRIPTION, SKIN_PROBLEMS } from './skin-labels.js';

export interface ChatbotScan {
  skinType: string;
  problems: string[];
  date: Date;
}

export interface ChatbotContext {
  message: string;
  latestScan: ChatbotScan | null;
  allIngredients: IngredientView[];
  /** Pemilih bahan aktif (lihat selectIngredients). */
  pick: (skinType: string | undefined, problems: string[]) => IngredientView[];
}

const NOTE = '\n\nInformasi umum, bukan diagnosis medis.';

/**
 * Chatbot skincare berbasis aturan sederhana (port dari _reply() di chatbot_screen.dart).
 * Belum memakai model NLP; ganti fungsi ini bila model percakapan sudah siap.
 */
export function chatbotReply(ctx: ChatbotContext): string {
  const t = ctx.message.toLowerCase();
  const s = ctx.latestScan;

  if (t.includes('scan') || t.includes('hasil')) {
    if (!s) {
      return 'Kamu belum punya hasil scan. Buka menu Scan di Beranda untuk mulai.';
    }
    const names = ctx
      .pick(s.skinType, s.problems)
      .slice(0, 3)
      .map((e) => e.name)
      .join(', ');
    const masalah = s.problems.length === 0 ? 'tidak ada masalah terdeteksi' : s.problems.join(', ');
    return `Scan terakhirmu (${formatTanggal(s.date)}): kulit ${s.skinType.toLowerCase()}, masalah: ${masalah}. Bahan aktif yang relevan: ${names}.${NOTE}`;
  }

  for (const i of ctx.allIngredients) {
    const key = i.name.toLowerCase().split(' ')[0];
    if (t.includes(key)) {
      return `${i.name}: ${i.benefit}.\nCatatan: ${i.note}${NOTE}`;
    }
  }

  for (const p of SKIN_PROBLEMS) {
    if (t.includes(p.toLowerCase()) || (p === 'Berjerawat' && t.includes('jerawat'))) {
      const names = ctx
        .pick(undefined, [p])
        .slice(0, 3)
        .map((e) => e.name)
        .join(', ');
      return `Untuk ${p.toLowerCase()}, bahan aktif yang sering dipakai: ${names}. ${PROBLEM_DESCRIPTION[p]}.${NOTE}`;
    }
  }

  if (t.includes('bahan')) {
    if (!s) {
      const list = ctx.allIngredients
        .slice(0, 4)
        .map((e) => e.name)
        .join(', ');
      return `Beberapa bahan aktif populer: ${list}. Scan wajah dulu agar saranku sesuai kulitmu.`;
    }
    const list = ctx
      .pick(s.skinType, s.problems)
      .map((e) => e.name)
      .join(', ');
    return `Sesuai scan terakhirmu, bahan aktif yang relevan: ${list}.${NOTE}`;
  }

  if (t.includes('urutan') || t.includes('rutin') || t.includes('langkah')) {
    return `Pagi: pembersih, serum, pelembab, tabir surya.\nMalam: pembersih, serum, pelembab.\nTabir surya hanya dipakai di pagi hari.${NOTE}`;
  }

  if (t.includes('tidur')) {
    return `Orang dewasa umumnya dianjurkan tidur 7–9 jam per malam dengan jam tidur yang teratur. Tidur cukup mendukung kesehatan umum, termasuk kulit.${NOTE}`;
  }

  if (t.includes('makan') || t.includes('minum') || t.includes('air')) {
    return `Padukan sayur, buah, protein, dan cukup air putih (sekitar 1,5–2 liter per hari untuk kebanyakan orang dewasa).${NOTE}`;
  }

  return 'Aku belum paham pertanyaan itu. Coba tanya soal hasil scan, bahan aktif, urutan skincare, atau masalah kulit seperti jerawat dan kusam.';
}
