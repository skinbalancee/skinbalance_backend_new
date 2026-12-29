import { Body, Controller, Get, Put, Query } from '@nestjs/common';
import { CurrentUser } from '../common/decorators/current-user.decorator.js';
import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { SleepQueryDto, UpsertSleepDto } from './dto/sleep.dto.js';
import { SleepService } from './sleep.service.js';

@Controller('sleep-logs')
export class SleepController {
  constructor(private readonly sleep: SleepService) {}

  /** Simpan tidur satu tanggal (default hari ini). Menyimpan lagi di tanggal yang sama = menimpa. */
  @Put()
  upsert(@CurrentUser() user: AuthUser, @Body() dto: UpsertSleepDto) {
    return this.sleep.upsert(user.id, dto);
  }

  /** Catatan N hari terakhir (lama ke baru) beserta rata-rata jam tidur. */
  @Get()
  list(@CurrentUser() user: AuthUser, @Query() query: SleepQueryDto) {
    return this.sleep.list(user.id, query.days);
  }
}
