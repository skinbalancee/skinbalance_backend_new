import { modelKey } from './skin-labels.js';

export interface CatalogProduct {
  id: string;
  name: string;
  brand: string;
  type: string;
  skinType: string;
  concern: string;
  activeIngredient: string;
  size: string;
  releaseYear: number;
  shopeeUrl: string | null;
  imageUrl: string | null;
}

/** Bentuk respons produk; nama field sengaja sama dengan RecommendedProduct di aplikasi Flutter. */
export interface ProductView {
  id: string;
  produk: string;
  brand: string;
  jenisProduk: string;
  bahanAktif: string;
  untukKulit: string;
  masalahKulit: string;
  ukuran: string;
  tahunRilis: number;
  imageUrl: string | null;
  shopeeUrl: string;
}

export interface RecommendedProduct extends ProductView {
  skor: number;
}

export interface RecommendResult {
  items: RecommendedProduct[];
  catatan: string | null;
}

export function toProductView(p: CatalogProduct): ProductView {
  return {
    id: p.id,
    produk: p.name,
    brand: p.brand,
    jenisProduk: p.type,
    bahanAktif: p.activeIngredient,
    untukKulit: p.skinType,
    masalahKulit: p.concern,
    ukuran: p.size,
    tahunRilis: p.releaseYear,
    imageUrl: p.imageUrl,
    // Kosong = pencarian Shopee (sama seperti perilaku di aplikasi).
    shopeeUrl:
      p.shopeeUrl ?? `https://shopee.co.id/search?keyword=${encodeURIComponent(p.name)}`,
  };
}

/**
 * Rekomendasi produk berbasis aturan (port dari recommendLocal() di aplikasi Flutter).
 *  1. Cocok jenis kulit DAN salah satu masalah.
 *  2. Bila kosong, longgarkan: cukup cocok salah satu masalah (+ catatan).
 *  3. Urut: skor, tahun rilis terbaru, nama. Maksimal 2 produk per jenis agar variatif.
 *
 * Setiap produk di katalog punya satu masalah sasaran, jadi `skor` selalu 1.
 * Field ini dipertahankan supaya nanti bisa diganti skor dari model rekomendasi.
 */
export function recommendProducts(
  catalog: CatalogProduct[],
  skinType: string,
  problems: string[],
  topK = 6,
): RecommendResult {
  const skin = modelKey(skinType);
  const masalah = new Set(problems.map(modelKey));

  let catatan: string | null = null;
  let rows = catalog.filter((r) => r.skinType === skin && masalah.has(r.concern));
  if (rows.length === 0 && masalah.size > 0) {
    rows = catalog.filter((r) => masalah.has(r.concern));
    if (rows.length > 0) {
      catatan =
        'Belum ada produk untuk kombinasi jenis kulit dan masalah ini, ditampilkan produk untuk masalah yang sama.';
    }
  }
  if (rows.length === 0) {
    return { items: [], catatan: 'Belum ada produk yang cocok.' };
  }

  const sorted = [...rows].sort((a, b) => {
    const y = b.releaseYear - a.releaseYear;
    if (y !== 0) return y;
    return a.name < b.name ? -1 : a.name > b.name ? 1 : 0;
  });

  const hasil: RecommendedProduct[] = [];
  const sisa: RecommendedProduct[] = [];
  const perJenis = new Map<string, number>();
  for (const r of sorted) {
    const item: RecommendedProduct = { ...toProductView(r), skor: 1 };
    const n = perJenis.get(r.type) ?? 0;
    if (n < 2) {
      hasil.push(item);
      perJenis.set(r.type, n + 1);
    } else {
      sisa.push(item);
    }
  }
  return { items: [...hasil, ...sisa].slice(0, topK), catatan };
}
