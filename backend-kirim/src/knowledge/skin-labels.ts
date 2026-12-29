// Label hasil scan. Nilai tampilan (dipakai aplikasi) vs kunci yang dipakai katalog/model.
// Diport dari lib/ui/skin_labels.dart di aplikasi Flutter.

export const SKIN_TYPES = ['Berminyak', 'Kering', 'Normal', 'Sensitif'] as const;
export type SkinType = (typeof SKIN_TYPES)[number];

export const SKIN_PROBLEMS = [
  'Flek hitam',
  'Berjerawat',
  'Bekas jerawat',
  'Penuaan',
  'Dehidrasi',
  'Kusam',
  'Iritasi',
  'Pori besar',
] as const;
export type SkinProblem = (typeof SKIN_PROBLEMS)[number];

export const GENDERS = ['Perempuan', 'Laki-laki'] as const;
export type Gender = (typeof GENDERS)[number];

/** Tampilan -> kunci model, mis. "Berjerawat" -> "jerawat", "Pori besar" -> "pori besar". */
export function modelKey(display: string): string {
  return display === 'Berjerawat' ? 'jerawat' : display.toLowerCase();
}

/** Kunci model -> tampilan, mis. "jerawat" -> "Berjerawat". */
export function displayLabel(key: string): string {
  if (key === 'jerawat') return 'Berjerawat';
  if (!key) return key;
  return key[0].toUpperCase() + key.slice(1);
}

/** Menerima "Berminyak" maupun "berminyak"; mengembalikan undefined bila tidak dikenal. */
export function normalizeSkinType(input: unknown): SkinType | undefined {
  if (typeof input !== 'string') return undefined;
  const t = input.trim().toLowerCase();
  return SKIN_TYPES.find((s) => s.toLowerCase() === t);
}

/** Menerima label tampilan ("Berjerawat") maupun kunci model ("jerawat"). */
export function normalizeProblem(input: unknown): SkinProblem | undefined {
  if (typeof input !== 'string') return undefined;
  const t = input.trim().toLowerCase();
  return SKIN_PROBLEMS.find((p) => p.toLowerCase() === t || modelKey(p) === t);
}

export const SKIN_TYPE_DESCRIPTION: Record<SkinType, string> = {
  Berminyak: 'Produksi minyak cenderung berlebih, terutama di area T-zone.',
  Kering: 'Kulit kurang minyak dan kelembapan, sering terasa kencang.',
  Normal: 'Kulit relatif seimbang, tidak terlalu berminyak maupun kering.',
  Sensitif: 'Kulit mudah bereaksi, misalnya kemerahan atau perih.',
};

export const PROBLEM_DESCRIPTION: Record<SkinProblem, string> = {
  'Flek hitam': 'Bercak gelap akibat pigmentasi',
  Berjerawat: 'Ada jerawat atau komedo aktif',
  'Bekas jerawat': 'Noda atau tekstur sisa jerawat',
  Penuaan: 'Garis halus dan kulit kurang kenyal',
  Dehidrasi: 'Kulit kekurangan air',
  Kusam: 'Kulit tampak kurang cerah',
  Iritasi: 'Kemerahan atau rasa perih',
  'Pori besar': 'Pori tampak membesar',
};
