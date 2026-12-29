import { Body, Controller, Get, Put, Query } from '@nestjs/common';
import { CurrentUser } from '../common/decorators/current-user.decorator.js';
import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { SetWaterDto, WaterQueryDto } from './dto/water.dto.js';
import { WaterService } from './water.service.js';

@Controller('water')
export class WaterController {
  constructor(private readonly water: WaterService) {}

  /** Gelas air putih satu hari (default hari ini). Hari tanpa catatan = 0 gelas. */
  @Get()
  get(@CurrentUser() user: AuthUser, @Query() query: WaterQueryDto) {
    return this.water.get(user.id, query.date);
  }

  /** Set jumlah gelas (bukan menambah). */
  @Put()
  set(@CurrentUser() user: AuthUser, @Body() dto: SetWaterDto) {
    return this.water.set(user.id, dto);
  }
}
