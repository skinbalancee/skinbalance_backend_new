import { Body, Controller, Delete, Get, HttpCode, Param, ParseUUIDPipe, Post, Query } from '@nestjs/common';
import { CurrentUser } from '../common/decorators/current-user.decorator.js';
import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { DietService } from './diet.service.js';
import { CreateDietLogDto, DietQueryDto } from './dto/diet.dto.js';

@Controller('diet-logs')
export class DietController {
  constructor(private readonly diet: DietService) {}

  @Post()
  create(@CurrentUser() user: AuthUser, @Body() dto: CreateDietLogDto) {
    return this.diet.create(user.id, dto);
  }

  /** Catatan makan satu hari (default hari ini). */
  @Get()
  list(@CurrentUser() user: AuthUser, @Query() query: DietQueryDto) {
    return this.diet.list(user.id, query.date);
  }

  @Delete(':id')
  @HttpCode(204)
  async remove(@CurrentUser() user: AuthUser, @Param('id', ParseUUIDPipe) id: string): Promise<void> {
    await this.diet.remove(user.id, id);
  }
}
