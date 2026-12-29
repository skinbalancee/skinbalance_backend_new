import { Column, Entity, Index, JoinColumn, ManyToOne, PrimaryGeneratedColumn, Unique } from 'typeorm';
import type { Relation } from 'typeorm';
import { Ingredient } from './ingredient.entity.js';

/**
 * Aturan "bahan ini relevan untuk apa": satu baris = satu bahan untuk satu masalah kulit
 * atau satu jenis kulit. `rank` kecil = lebih diprioritaskan.
 */
@Entity('ingredient_targets')
@Unique(['ingredientId', 'kind', 'target'])
export class IngredientTarget {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'ingredient_id', type: 'uuid' })
  ingredientId: string;

  @ManyToOne(() => Ingredient, (ingredient) => ingredient.targets, {
    nullable: false,
    onDelete: 'CASCADE',
  })
  @JoinColumn({ name: 'ingredient_id' })
  ingredient: Relation<Ingredient>;

  /** "problem" (target = label masalah) atau "skin_type" (target = jenis kulit). */
  @Index()
  @Column({ type: 'varchar', length: 20 })
  kind: 'problem' | 'skin_type';

  @Column({ type: 'varchar', length: 50 })
  target: string;

  @Column({ type: 'int', default: 0 })
  rank: number;
}
