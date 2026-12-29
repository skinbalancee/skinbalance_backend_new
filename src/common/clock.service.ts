import { Global, Injectable, Module } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { todayString } from './date.util.js';

/** "Hari ini" mengikuti zona waktu aplikasi (APP_TIMEZONE, default Asia/Jakarta), bukan zona server. */
@Injectable()
export class ClockService {
  constructor(private readonly config: ConfigService) {}

  today(): string {
    return todayString(this.config.get<string>('APP_TIMEZONE', 'Asia/Jakarta'));
  }
}

@Global()
@Module({ providers: [ClockService], exports: [ClockService] })
export class ClockModule {}
