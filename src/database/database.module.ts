import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { IngredientTarget } from '../ingredients/entities/ingredient-target.entity.js';
import { Ingredient } from '../ingredients/entities/ingredient.entity.js';
import { Product } from '../products/entities/product.entity.js';
import { SeedService } from './seed.service.js';

@Module({
  imports: [TypeOrmModule.forFeature([Ingredient, IngredientTarget, Product])],
  providers: [SeedService],
})
export class DatabaseModule {}
