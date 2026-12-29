import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { In, Repository } from 'typeorm';
import { recommendProducts } from '../knowledge/recommend-products.js';
import type { RecommendResult } from '../knowledge/recommend-products.js';
import { modelKey } from '../knowledge/skin-labels.js';
import { Product } from '../products/entities/product.entity.js';

/**
 * Rekomendasi produk. Saat ini berbasis aturan (sama dengan aplikasi).
 * Titik sambung model rekomendasi: ganti isi recommend() agar memanggil model Anda,
 * selama bentuk RecommendResult dipertahankan, aplikasi tidak perlu diubah.
 */
@Injectable()
export class RecommendationsService {
  constructor(@InjectRepository(Product) private readonly products: Repository<Product>) {}

  async recommend(skinType: string, problems: string[], topK = 6): Promise<RecommendResult> {
    if (problems.length === 0) return recommendProducts([], skinType, problems, topK);
    const catalog = await this.products.find({
      where: { concern: In(problems.map(modelKey)) },
    });
    return recommendProducts(catalog, skinType, problems, topK);
  }
}
