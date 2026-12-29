import { IsInt, IsOptional, Max, Min } from 'class-validator';
import { IsYmdDate } from '../../common/decorators/is-ymd-date.decorator.js';

export const MAX_GLASSES = 12;

export class SetWaterDto {
  /** Jumlah gelas (1 gelas = 250 ml), 0 sampai 12. */
  @IsInt()
  @Min(0)
  @Max(MAX_GLASSES)
  glasses: number;

  @IsOptional()
  @IsYmdDate()
  date?: string;
}

export class WaterQueryDto {
  @IsOptional()
  @IsYmdDate()
  date?: string;
}
