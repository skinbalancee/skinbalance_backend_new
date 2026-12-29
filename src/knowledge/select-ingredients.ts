import { FALLBACK_INGREDIENT_NAMES } from './ingredient-data.js';

export interface IngredientView {
  name: string;
  benefit: string;
  note: string;
}

export interface IngredientTargetRow {
  kind: 'problem' | 'skin_type';
  target: string;
  rank: number;
  ingredient: IngredientView;
}

/**
 * Memilih bahan aktif yang relevan (port dari ingredientsFor() di aplikasi Flutter).
 * Urutan: bahan untuk tiap masalah (sesuai urutan masalah), lalu bahan untuk jenis kulit.
 * Duplikat dibuang, hasil dibatasi `limit`.
 */
export function selectIngredients(
  targets: IngredientTargetRow[],
  allIngredients: IngredientView[],
  skinType: string | undefined,
  problems: string[],
  limit = 5,
): IngredientView[] {
  const result: IngredientView[] = [];
  const add = (list: IngredientView[]) => {
    for (const item of list) {
      if (!result.some((r) => r.name === item.name)) result.push(item);
    }
  };
  const forTarget = (kind: IngredientTargetRow['kind'], target: string) =>
    targets
      .filter((t) => t.kind === kind && t.target === target)
      .sort((a, b) => a.rank - b.rank)
      .map((t) => t.ingredient);

  for (const p of problems) add(forTarget('problem', p));
  if (skinType) add(forTarget('skin_type', skinType));
  if (result.length === 0) {
    add(allIngredients.filter((i) => FALLBACK_INGREDIENT_NAMES.includes(i.name)));
  }
  return result.slice(0, limit);
}

/** Catatan singkat sesuai usia. Null bila usia belum diketahui. */
export function ageNote(age: number | null | undefined): string | null {
  if (age === null || age === undefined) return null;
  if (age < 18) {
    return 'Pilih bahan yang lembut. Hindari asam kuat dan bahan anti-penuaan kecuali disarankan dokter kulit.';
  }
  if (age < 25) {
    return 'Fokus pada pembersih lembut, pelembab, dan tabir surya tiap hari. Coba bahan aktif satu per satu.';
  }
  if (age < 35) {
    return 'Antioksidan seperti vitamin C di pagi hari bisa dipertimbangkan. Tabir surya tetap wajib.';
  }
  return 'Kulit cenderung butuh hidrasi lebih. Pelembab yang lebih kaya dan bahan seperti peptides bisa dipertimbangkan.';
}
