// Konten edukasi (bukan diagnosis medis). Diport dari lib/ui/skin_knowledge.dart.
// Data ini di-seed ke tabel `ingredients` dan `ingredient_targets` saat aplikasi pertama kali jalan.

export interface IngredientSeed {
  name: string;
  benefit: string;
  note: string;
}

export const INGREDIENT_SEEDS: IngredientSeed[] = [
  {
    name: 'Niacinamide',
    benefit: 'Membantu mengontrol minyak dan meratakan warna kulit',
    note: 'Mulai bertahap, uji di area kecil dulu.',
  },
  {
    name: 'Salicylic acid',
    benefit: 'Membantu membersihkan pori dan komedo',
    note: 'Bisa membuat kulit kering. Pakai bertahap dan gunakan tabir surya.',
  },
  {
    name: 'Zinc PCA',
    benefit: 'Membantu mengontrol minyak berlebih',
    note: 'Biasanya ditoleransi baik, tetap uji di area kecil.',
  },
  {
    name: 'Tea tree',
    benefit: 'Membantu menenangkan jerawat ringan',
    note: 'Bisa memicu iritasi pada kulit sensitif.',
  },
  {
    name: 'Vitamin C',
    benefit: 'Antioksidan yang membantu mencerahkan kulit',
    note: 'Sebaiknya dipakai pagi hari bersama tabir surya.',
  },
  {
    name: 'Alpha arbutin',
    benefit: 'Membantu menyamarkan noda gelap',
    note: 'Hasil butuh waktu, tabir surya tetap wajib.',
  },
  {
    name: 'Licorice extract',
    benefit: 'Membantu mencerahkan dan menenangkan kulit',
    note: 'Uji di area kecil bila kulit sensitif.',
  },
  {
    name: 'Centella asiatica',
    benefit: 'Membantu menenangkan kulit yang iritasi',
    note: 'Umumnya lembut, cocok untuk kulit sensitif.',
  },
  {
    name: 'Peptides',
    benefit: 'Mendukung kekenyalan dan tampilan kulit yang lebih halus',
    note: 'Cocok dipakai rutin bersama pelembab.',
  },
  {
    name: 'Hyaluronic acid',
    benefit: 'Membantu menjaga kelembapan kulit',
    note: 'Pakai di kulit yang masih lembap lalu tutup dengan pelembab.',
  },
  {
    name: 'Ceramide',
    benefit: 'Membantu memperkuat skin barrier',
    note: 'Umumnya aman untuk semua jenis kulit.',
  },
  {
    name: 'Aloe vera',
    benefit: 'Membantu melembapkan dan menenangkan kulit',
    note: 'Pastikan tidak ada alergi sebelum dipakai.',
  },
  {
    name: 'Lactic acid',
    benefit: 'Eksfoliasi lembut untuk mengangkat sel kulit mati',
    note: 'Batasi 1–2 kali seminggu dan pakai tabir surya.',
  },
  {
    name: 'Glycolic acid',
    benefit: 'Eksfoliasi untuk kulit kusam dan tekstur tidak rata',
    note: 'Cukup kuat, mulai dari konsentrasi rendah.',
  },
];

/** Urutan di dalam list = prioritas (rank 0 paling atas). */
export const INGREDIENTS_BY_PROBLEM: Record<string, string[]> = {
  Berjerawat: ['Salicylic acid', 'Niacinamide', 'Zinc PCA', 'Tea tree'],
  'Bekas jerawat': ['Niacinamide', 'Vitamin C', 'Alpha arbutin', 'Centella asiatica'],
  Penuaan: ['Peptides', 'Vitamin C', 'Hyaluronic acid'],
  Dehidrasi: ['Hyaluronic acid', 'Ceramide', 'Aloe vera'],
  Kusam: ['Vitamin C', 'Lactic acid', 'Glycolic acid'],
  Iritasi: ['Centella asiatica', 'Ceramide', 'Aloe vera'],
  'Pori besar': ['Niacinamide', 'Salicylic acid', 'Zinc PCA'],
  'Flek hitam': ['Alpha arbutin', 'Vitamin C', 'Licorice extract', 'Niacinamide'],
};

export const INGREDIENTS_BY_SKIN_TYPE: Record<string, string[]> = {
  Berminyak: ['Niacinamide', 'Zinc PCA'],
  Kering: ['Hyaluronic acid', 'Ceramide'],
  Sensitif: ['Centella asiatica'],
};

/** Dipakai bila tidak ada bahan yang cocok sama sekali. */
export const FALLBACK_INGREDIENT_NAMES = ['Niacinamide', 'Hyaluronic acid'];
