import { Injectable, Logger, OnApplicationBootstrap } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { IngredientTarget } from '../ingredients/entities/ingredient-target.entity.js';
import { Ingredient } from '../ingredients/entities/ingredient.entity.js';
import {
  INGREDIENT_SEEDS,
  INGREDIENTS_BY_PROBLEM,
  INGREDIENTS_BY_SKIN_TYPE,
} from '../knowledge/ingredient-data.js';
import { Product } from '../products/entities/product.entity.js';
import productLinks from './data/product-links.json' with { type: 'json' };
import products from './data/products.json' with { type: 'json' };

/**
 * Mengisi data awal (bahan aktif + katalog produk) saat tabelnya masih kosong.
 * Aman dijalankan berulang: tabel yang sudah berisi tidak disentuh.
 * Matikan dengan AUTO_SEED=false.
 */
@Injectable()
export class SeedService implements OnApplicationBootstrap {
  private readonly logger = new Logger(SeedService.name);

  constructor(
    @InjectRepository(Ingredient) private readonly ingredients: Repository<Ingredient>,
    @InjectRepository(IngredientTarget) private readonly targets: Repository<IngredientTarget>,
    @InjectRepository(Product) private readonly productRepo: Repository<Product>,
    private readonly config: ConfigService,
  ) {}

  async onApplicationBootstrap(): Promise<void> {
    if (this.config.get<string>('AUTO_SEED', 'true') === 'false') return;
    await this.seedIngredients();
    await this.seedProducts();
  }

  private async seedIngredients(): Promise<void> {
    if ((await this.ingredients.count()) > 0) return;
    const saved = await this.ingredients.save(
      INGREDIENT_SEEDS.map((seed, index) => this.ingredients.create({ ...seed, sortOrder: index })),
    );
    const idByName = new Map(saved.map((i) => [i.name, i.id]));

    const rows: Partial<IngredientTarget>[] = [];
    const addAll = (kind: 'problem' | 'skin_type', map: Record<string, string[]>) => {
      for (const [target, names] of Object.entries(map)) {
        names.forEach((name, rank) => {
          const ingredientId = idByName.get(name);
          if (!ingredientId) throw new Error(`Bahan "${name}" tidak ada di INGREDIENT_SEEDS`);
          rows.push({ ingredientId, kind, target, rank });
        });
      }
    };
    addAll('problem', INGREDIENTS_BY_PROBLEM);
    addAll('skin_type', INGREDIENTS_BY_SKIN_TYPE);
    await this.targets.save(rows.map((r) => this.targets.create(r)));
    this.logger.log(`Seed: ${saved.length} bahan aktif, ${rows.length} aturan target`);
  }

  private async seedProducts(): Promise<void> {
    if ((await this.productRepo.count()) > 0) return;
    const ingredients = await this.ingredients.find();
    const idByName = new Map(ingredients.map((i) => [i.name.toLowerCase(), i.id]));
    const links = productLinks as Record<string, { shopeeUrl: string | null; imageUrl: string | null }>;

    const entities = products.map((p) =>
      this.productRepo.create({
        ...p,
        shopeeUrl: links[p.name.toLowerCase()]?.shopeeUrl ?? null,
        imageUrl: links[p.name.toLowerCase()]?.imageUrl ?? null,
        ingredientId: idByName.get(p.activeIngredient.toLowerCase()) ?? null,
      }),
    );
    await this.productRepo.save(entities, { chunk: 50 });
    this.logger.log(`Seed: ${entities.length} produk katalog`);
  }
}
