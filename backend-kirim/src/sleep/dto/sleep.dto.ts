import { IsIn, IsInt, IsNumber, IsOptional, Max, Min } from 'class-validator';
import { IsYmdDate } from '../../common/decorators/is-ymd-date.decorator.js';

export const SLEEP_QUALITIES = ['Kurang', 'Cukup', 'Baik'] as const;

export class UpsertSleepDto {
  /** YYYY-MM-DD, default hari ini. Tidak boleh di masa depan. */
  @IsOptional()
  @IsYmdDate()
  date?: string;

  @IsNumber({ maxDecimalPlaces: 1 })
  @Min(0)
  @Max(24)
  hours: number;

  @IsIn(SLEEP_QUALITIES)
  quality: string;
}

export class SleepQueryDto {
  @IsOptional()
  @IsInt()
  @Min(1)
  @Max(90)
  days?: number = 7;
}
