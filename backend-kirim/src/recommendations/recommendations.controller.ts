import { Controller, Get, Query } from '@nestjs/common';
import { RecommendQueryDto } from './dto/recommend-query.dto.js';
import { RecommendationsService } from './recommendations.service.js';

@Controller('recommendations')
export class RecommendationsController {
  constructor(private readonly recommendations: RecommendationsService) {}

  /** Rekomendasi produk untuk jenis kulit dan masalah tertentu (tanpa harus punya scan). */
  @Get()
  recommend(@Query() query: RecommendQueryDto) {
    return this.recommendations.recommend(query.skinType, query.problems ?? [], query.topK);
  }
}
