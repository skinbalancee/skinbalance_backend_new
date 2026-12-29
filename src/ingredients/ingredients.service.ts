import { Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ageNote, selectIngredients } from '../knowledge/select-ingredients.js';
import type { IngredientTargetRow, IngredientView } from '../knowledge/select-ingredients.js';
import { Ingredient } from './entities/ingredient.entity.js';

export interface IngredientKnowledge {
  all: IngredientView[];
  targets: IngredientTargetRow[];
}

@Injectable()
export class IngredientsService {
  constructor(@InjectRepository(Ingredient) private readonly ingredients: Repository<Ingredient>) {}

  /** Semua bahan aktif beserta aturan targetnya (tabel kecil, aman dimuat utuh). */
  async loadKnowledge(): Promise<IngredientKnowledge> {
    const rows = await this.ingredients.find({
      relations: { targets: true },
      order: { sortOrder: 'ASC' },
    });
    const all = rows.map((i) => ({ name: i.name, benefit: i.benefit, note: i.note }));
    const targets = rows.flatMap((i) =>
      i.targets.map((t) => ({
        kind: t.kind,
        target: t.target,
        rank: t.rank,
        ingredient: { name: i.name, benefit: i.benefit, note: i.note },
      })),
    );
    return { all, targets };
  }

  async findAll(): Promise<IngredientView[]> {
    return (await this.loadKnowledge()).all;
  }

  async recommend(skinType: string | undefined, problems: string[], limit = 5): Promise<IngredientView[]> {
    const { all, targets } = await this.loadKnowledge();
    return selectIngredients(targets, all, skinType, problems, limit);
  }

  async recommendWithNote(skinType: string | undefined, problems: string[], age?: number) {
    return {
      ingredients: await this.recommend(skinType, problems),
      ageNote: ageNote(age),
    };
  }
}
