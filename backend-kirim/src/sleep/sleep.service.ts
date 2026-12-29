import { BadRequestException, Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { MoreThanOrEqual, Repository } from 'typeorm';
import { ClockService } from '../common/clock.service.js';
import { addDays } from '../common/date.util.js';
import { UpsertSleepDto } from './dto/sleep.dto.js';
import { SleepLog } from './entities/sleep-log.entity.js';

const view = (l: SleepLog) => ({ date: l.date, hours: l.hours, quality: l.quality });

@Injectable()
export class SleepService {
  constructor(
    @InjectRepository(SleepLog) private readonly logs: Repository<SleepLog>,
    private readonly clock: ClockService,
  ) {}

  /** Simpan catatan tidur untuk satu tanggal; bila sudah ada, dianggap koreksi (menimpa). */
  async upsert(userId: string, dto: UpsertSleepDto) {
    const today = this.clock.today();
    const date = dto.date ?? today;
    if (date > today) throw new BadRequestException('Tanggal tidak boleh di masa depan');
    await this.logs.upsert({ userId, date, hours: dto.hours, quality: dto.quality }, ['userId', 'date']);
    return view(await this.logs.findOneByOrFail({ userId, date }));
  }

  async list(userId: string, days = 7) {
    const from = addDays(this.clock.today(), -(days - 1));
    const rows = await this.logs.find({
      where: { userId, date: MoreThanOrEqual(from) },
      order: { date: 'ASC' },
    });
    const average = rows.length
      ? Math.round((rows.reduce((sum, r) => sum + r.hours, 0) / rows.length) * 10) / 10
      : null;
    return { items: rows.map(view), averageHours: average, from, days };
  }
}
