import { BadRequestException, Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ClockService } from '../common/clock.service.js';
import { CreateDietLogDto } from './dto/diet.dto.js';
import { DietLog } from './entities/diet-log.entity.js';

const view = (l: DietLog) => ({
  id: l.id,
  date: l.date,
  mealTime: l.mealTime,
  note: l.note,
  createdAt: l.createdAt,
});

@Injectable()
export class DietService {
  constructor(
    @InjectRepository(DietLog) private readonly logs: Repository<DietLog>,
    private readonly clock: ClockService,
  ) {}

  async create(userId: string, dto: CreateDietLogDto) {
    const today = this.clock.today();
    const date = dto.date ?? today;
    if (date > today) throw new BadRequestException('Tanggal tidak boleh di masa depan');
    const saved = await this.logs.save(
      this.logs.create({ userId, date, mealTime: dto.mealTime, note: dto.note }),
    );
    return view(saved);
  }

  async list(userId: string, date?: string) {
    const day = date ?? this.clock.today();
    const rows = await this.logs.find({ where: { userId, date: day }, order: { createdAt: 'ASC' } });
    return { date: day, items: rows.map(view) };
  }

  async remove(userId: string, id: string): Promise<void> {
    const log = await this.logs.findOne({ where: { id, userId } });
    if (!log) throw new NotFoundException('Catatan makan tidak ditemukan');
    await this.logs.remove(log);
  }
}
