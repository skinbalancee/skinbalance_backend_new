import {
  Column,
  CreateDateColumn,
  Entity,
  Index,
  JoinColumn,
  ManyToOne,
  PrimaryGeneratedColumn,
  UpdateDateColumn,
} from 'typeorm';
import { Ingredient } from '../../ingredients/entities/ingredient.entity.js';

/** Produk skincare dari katalog SKIC. Nilai skinType/concern memakai kunci model (huruf kecil). */
@Entity('products')
export class Product {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ type: 'varchar', length: 100 })
  brand: string;

  @Column({ type: 'varchar', length: 255, unique: true })
  name: string;

  /** serum, toner, sunscreen, moisturizer, facial wash, cleanser, eksfoliator */
  @Index()
  @Column({ type: 'varchar', length: 30 })
  type: string;

  @Index()
  @Column({ name: 'skin_type', type: 'varchar', length: 20 })
  skinType: string;

  @Index()
  @Column({ type: 'varchar', length: 30 })
  concern: string;

  @Column({ name: 'active_ingredient', type: 'varchar', length: 100 })
  activeIngredient: string;

  @Column({ type: 'varchar', length: 30 })
  size: string;

  @Column({ name: 'release_year', type: 'int' })
  releaseYear: number;

  @Column({ name: 'shopee_url', type: 'text', nullable: true })
  shopeeUrl: string | null;

  @Column({ name: 'image_url', type: 'text', nullable: true })
  imageUrl: string | null;

  /** Terisi bila bahan aktifnya ada di tabel ingredients (sebagian bahan, mis. botanical oils, tidak ada). */
  @Column({ name: 'ingredient_id', type: 'uuid', nullable: true })
  ingredientId: string | null;

  @ManyToOne(() => Ingredient, { nullable: true, onDelete: 'SET NULL' })
  @JoinColumn({ name: 'ingredient_id' })
  ingredient: Ingredient | null;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  @UpdateDateColumn({ name: 'updated_at' })
  updatedAt: Date;
}
