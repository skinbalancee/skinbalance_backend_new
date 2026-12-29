import { describe, expect, it } from 'vitest';
import { chatbotReply } from './chatbot-rules.js';
import { compareScans } from './compare-scans.js';
import { INGREDIENT_SEEDS, INGREDIENTS_BY_PROBLEM, INGREDIENTS_BY_SKIN_TYPE } from './ingredient-data.js';
import { recommendProducts } from './recommend-products.js';
import type { CatalogProduct } from './recommend-products.js';
import { ageNote, selectIngredients } from './select-ingredients.js';
import type { IngredientTargetRow } from './select-ingredients.js';
import { displayLabel, modelKey, normalizeProblem, normalizeSkinType } from './skin-labels.js';
import products from '../database/data/products.json' with { type: 'json' };

const all = INGREDIENT_SEEDS;
const byName = new Map(all.map((i) => [i.name, i]));
const targets: IngredientTargetRow[] = [];
for (const [target, names] of Object.entries(INGREDIENTS_BY_PROBLEM)) {
  names.forEach((n, rank) => targets.push({ kind: 'problem', target, rank, ingredient: byName.get(n)! }));
}
for (const [target, names] of Object.entries(INGREDIENTS_BY_SKIN_TYPE)) {
  names.forEach((n, rank) => targets.push({ kind: 'skin_type', target, rank, ingredient: byName.get(n)! }));
}
const catalog: CatalogProduct[] = products.map((p, i) => ({
  ...p,
  id: String(i),
  shopeeUrl: null,
  imageUrl: null,
}));

describe('label', () => {
  it('modelKey/displayLabel saling balik untuk "Berjerawat"', () => {
    expect(modelKey('Berjerawat')).toBe('jerawat');
    expect(displayLabel('jerawat')).toBe('Berjerawat');
    expect(modelKey('Pori besar')).toBe('pori besar');
  });
  it('normalisasi menerima huruf kecil dan kunci model', () => {
    expect(normalizeSkinType(' berminyak ')).toBe('Berminyak');
    expect(normalizeSkinType('aneh')).toBeUndefined();
    expect(normalizeProblem('jerawat')).toBe('Berjerawat');
    expect(normalizeProblem('flek hitam')).toBe('Flek hitam');
    expect(normalizeProblem(42)).toBeUndefined();
  });
});

describe('selectIngredients', () => {
  it('jerawat + berminyak: urutan prioritas, tanpa duplikat, maksimal 5', () => {
    const names = selectIngredients(targets, all, 'Berminyak', ['Berjerawat', 'Pori besar']).map((i) => i.name);
    expect(names).toEqual(['Salicylic acid', 'Niacinamide', 'Zinc PCA', 'Tea tree', 'Vitamin C'].slice(0, 4));
    expect(new Set(names).size).toBe(names.length);
    expect(names.length).toBeLessThanOrEqual(5);
  });
  it('tanpa masalah dan tanpa target: pakai cadangan', () => {
    expect(selectIngredients(targets, all, 'Normal', []).map((i) => i.name)).toEqual(['Niacinamide', 'Hyaluronic acid']);
  });
  it('jenis kulit ditambahkan setelah bahan masalah', () => {
    const names = selectIngredients(targets, all, 'Sensitif', ['Iritasi']).map((i) => i.name);
    expect(names).toEqual(['Centella asiatica', 'Ceramide', 'Aloe vera']);
  });
});

describe('ageNote', () => {
  it('null bila usia tidak diketahui, dan berbeda per rentang', () => {
    expect(ageNote(null)).toBeNull();
    expect(new Set([ageNote(15), ageNote(20), ageNote(30), ageNote(40)]).size).toBe(4);
  });
});

describe('recommendProducts', () => {
  it('katalog punya 69 produk dengan nama unik', () => {
    expect(catalog).toHaveLength(69);
    expect(new Set(catalog.map((p) => p.name)).size).toBe(69);
  });
  it('hanya produk yang cocok kulit dan masalah', () => {
    const r = recommendProducts(catalog, 'Berminyak', ['Berjerawat'], 10);
    expect(r.catatan).toBeNull();
    expect(r.items.length).toBeGreaterThan(0);
    expect(r.items.every((p) => p.untukKulit === 'berminyak' && p.masalahKulit === 'jerawat')).toBe(true);
  });
  it('urut dari tahun rilis terbaru', () => {
    const years = recommendProducts(catalog, 'Berminyak', ['Berjerawat'], 20).items.map((p) => p.tahunRilis);
    // dalam kelompok "maks 2 per jenis" urutan tahun menurun; cek dua pertama
    expect(years[0]).toBeGreaterThanOrEqual(years[1]);
  });
  it('maksimal 2 per jenis pada hasil teratas', () => {
    const items = recommendProducts(catalog, 'Sensitif', ['Iritasi', 'Dehidrasi'], 6).items;
    const per: Record<string, number> = {};
    items.forEach((p) => (per[p.jenisProduk] = (per[p.jenisProduk] ?? 0) + 1));
    expect(Math.max(...Object.values(per))).toBeLessThanOrEqual(2);
  });
  it('melonggarkan ke masalah yang sama bila kombinasi tidak ada', () => {
    const r = recommendProducts(catalog, 'Kering', ['Flek hitam']);
    expect(r.catatan).toMatch(/Belum ada produk untuk kombinasi/);
    expect(r.items.length).toBeGreaterThan(0);
  });
  it('tanpa masalah: kosong dengan catatan', () => {
    const r = recommendProducts(catalog, 'Normal', []);
    expect(r.items).toEqual([]);
    expect(r.catatan).toBe('Belum ada produk yang cocok.');
  });
  it('shopeeUrl cadangan berupa pencarian', () => {
    const [first] = recommendProducts(catalog, 'Berminyak', ['Berjerawat']).items;
    expect(first.shopeeUrl).toContain('https://shopee.co.id/search?keyword=');
  });
});

describe('compareScans', () => {
  it('membaik bila masalah berkurang', () => {
    const c = compareScans(
      { skinType: 'Berminyak', problems: ['Berjerawat', 'Pori besar'] },
      { skinType: 'Berminyak', problems: ['Pori besar'] },
    );
    expect(c).toMatchObject({
      trend: 'improved',
      resolvedProblems: ['Berjerawat'],
      remainingProblems: ['Pori besar'],
      newProblems: [],
      skinTypeChanged: false,
    });
  });
  it('memburuk dan tetap', () => {
    expect(compareScans({ skinType: 'A', problems: [] }, { skinType: 'A', problems: ['Kusam'] }).trend).toBe('worsened');
    expect(compareScans({ skinType: 'A', problems: ['Kusam'] }, { skinType: 'B', problems: ['Iritasi'] })).toMatchObject({
      trend: 'unchanged',
      skinTypeChanged: true,
      newProblems: ['Iritasi'],
      resolvedProblems: ['Kusam'],
    });
  });
});

describe('chatbotReply', () => {
  const pick = (s: string | undefined, p: string[]) => selectIngredients(targets, all, s, p);
  const ctx = (message: string, withScan = true) => ({
    message,
    latestScan: withScan ? { skinType: 'Berminyak', problems: ['Berjerawat'], date: new Date(2026, 10, 5) } : null,
    allIngredients: all,
    pick,
  });
  it('hasil scan memakai tanggal berformat Indonesia', () => {
    expect(chatbotReply(ctx('hasil scan'))).toContain('(5 Nov 2026)');
  });
  it('tanpa scan diarahkan untuk scan', () => {
    expect(chatbotReply(ctx('scan', false))).toContain('belum punya hasil scan');
  });
  it('mengenali nama bahan dari kata pertamanya', () => {
    expect(chatbotReply(ctx('apa manfaat vitamin?'))).toMatch(/^Vitamin C:/);
  });
  it('urutan dan tidur', () => {
    expect(chatbotReply(ctx('urutan skincare'))).toContain('Pagi:');
    expect(chatbotReply(ctx('tips tidur'))).toContain('7–9 jam');
  });
});
