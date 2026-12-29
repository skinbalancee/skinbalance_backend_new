import { BadRequestException, Injectable } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { ClockService } from '../common/clock.service.js';
import { SetWaterDto } from './dto/water.dto.js';
import { WaterLog } from './entities/water-log.entity.js';

const GLASS_ML = 250;
const view = (date: string, glasses: number) => ({ date, glasses, milliliters: glasses * GLASS_ML });

@Injectable()
export class WaterService {
  constructor(
    @InjectRepository(WaterLog) private readonly logs: Repository<WaterLog>,
    private readonly clock: ClockService,
  ) {}

  async get(userId: string, date?: string) {
    const day = date ?? this.clock.today();
    const log = await this.logs.findOne({ where: { userId, date: day } });
    return view(day, log?.glasses ?? 0);
  }

  async set(userId: string, dto: SetWaterDto) {
    const today = this.clock.today();
    const date = dto.date ?? today;
    if (date > today) throw new BadRequestException('Tanggal tidak boleh di masa depan');
    await this.logs.upsert({ userId, date, glasses: dto.glasses }, ['userId', 'date']);
    return view(date, dto.glasses);
  }
}
