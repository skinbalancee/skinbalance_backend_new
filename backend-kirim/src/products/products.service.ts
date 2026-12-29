import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { toProductView } from '../knowledge/recommend-products.js';
import { ProductQueryDto } from './dto/product-query.dto.js';
import { Product } from './entities/product.entity.js';

const escapeLike = (s: string) => s.replace(/[\\%_]/g, (c) => `\\${c}`);

@Injectable()
export class ProductsService {
  constructor(@InjectRepository(Product) private readonly products: Repository<Product>) {}

  async search(query: ProductQueryDto) {
    const page = query.page ?? 1;
    const limit = query.limit ?? 20;
    const qb = this.products.createQueryBuilder('p');
    if (query.q) {
      qb.andWhere(`(p.name ILIKE :q ESCAPE '\\' OR p.brand ILIKE :q ESCAPE '\\')`, {
        q: `%${escapeLike(query.q)}%`,
      });
    }
    if (query.type) qb.andWhere('p.type = :type', { type: query.type });
    if (query.skinType) qb.andWhere('p.skinType = :skinType', { skinType: query.skinType });
    if (query.concern) qb.andWhere('p.concern = :concern', { concern: query.concern });
    if (query.ingredient) {
      qb.andWhere(`p.activeIngredient ILIKE :ing ESCAPE '\\'`, {
        ing: `%${escapeLike(query.ingredient)}%`,
      });
    }
    const [rows, total] = await qb
      .orderBy('p.brand', 'ASC')
      .addOrderBy('p.name', 'ASC')
      .skip((page - 1) * limit)
      .take(limit)
      .getManyAndCount();
    return { items: rows.map(toProductView), total, page, limit };
  }

  async findOne(id: string) {
    const product = await this.products.findOne({ where: { id } });
    if (!product) throw new NotFoundException('Produk tidak ditemukan');
    return toProductView(product);
  }
}
