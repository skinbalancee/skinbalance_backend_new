import { Controller, Get, Query } from '@nestjs/common';
import { IngredientRecommendQueryDto } from './dto/ingredient-recommend-query.dto.js';
import { IngredientsService } from './ingredients.service.js';

@Controller('ingredients')
export class IngredientsController {
  constructor(private readonly ingredients: IngredientsService) {}

  /** Semua bahan aktif (layar Bahan aktif). */
  @Get()
  findAll() {
    return this.ingredients.findAll();
  }

  /** Bahan aktif yang relevan untuk jenis kulit dan masalah tertentu. */
  @Get('recommend')
  recommend(@Query() query: IngredientRecommendQueryDto) {
    return this.ingredients.recommendWithNote(query.skinType, query.problems ?? [], query.age);
  }
}
