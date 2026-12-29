import { Transform } from 'class-transformer';
import { IsIn, IsNotEmpty, IsOptional, IsString, MaxLength } from 'class-validator';
import { IsYmdDate } from '../../common/decorators/is-ymd-date.decorator.js';
import { trimString } from '../../common/transformers.js';

export const MEAL_TIMES = ['Sarapan', 'Makan siang', 'Makan malam', 'Camilan'] as const;

export class CreateDietLogDto {
  @IsIn(MEAL_TIMES)
  mealTime: string;

  @Transform(trimString)
  @IsString()
  @IsNotEmpty({ message: 'Catatan makan wajib diisi' })
  @MaxLength(255)
  note: string;

  /** YYYY-MM-DD, default hari ini. */
  @IsOptional()
  @IsYmdDate()
  date?: string;
}

export class DietQueryDto {
  @IsOptional()
  @IsYmdDate()
  date?: string;
}
