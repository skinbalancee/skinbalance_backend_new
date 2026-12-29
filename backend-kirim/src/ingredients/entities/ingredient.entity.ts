import { Column, Entity, OneToMany, PrimaryGeneratedColumn } from 'typeorm';
import type { Relation } from 'typeorm';
import { IngredientTarget } from './ingredient-target.entity.js';

@Entity('ingredients')
export class Ingredient {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'varchar', length: 100, unique: true })
  name: string;

  @Column({ type: 'text' })
  benefit: string;

  @Column({ type: 'text' })
  note: string;

  /** Urutan tampil (sama dengan urutan daftar bahan di aplikasi). */
  @Column({ name: 'sort_order', type: 'int', default: 0 })
  sortOrder: number;

  @OneToMany(() => IngredientTarget, (target) => target.ingredient)
  targets: Relation<IngredientTarget[]>;
}
