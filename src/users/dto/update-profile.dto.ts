import { Transform } from 'class-transformer';
import { IsEmail, IsIn, IsInt, IsNotEmpty, IsOptional, IsString, Max, MaxLength, Min } from 'class-validator';
import { GENDERS } from '../../knowledge/skin-labels.js';
import type { Gender } from '../../knowledge/skin-labels.js';

const trim = ({ value }: { value: unknown }) => (typeof value === 'string' ? value.trim() : value);

export class UpdateProfileDto {
  @IsOptional()
  @Transform(trim)
  @IsString()
  @IsNotEmpty()
  @MaxLength(100)
  name?: string;

  @IsOptional()
  @Transform(({ value }) => (typeof value === 'string' ? value.trim().toLowerCase() : value))
  @IsEmail()
  @MaxLength(150)
  email?: string;

  // Sama dengan validasi di aplikasi: usia 10 sampai 90 tahun.
  @IsOptional()
  @IsInt()
  @Min(10)
  @Max(90)
  age?: number;

  @IsOptional()
  @IsIn(GENDERS)
  gender?: Gender;
}
