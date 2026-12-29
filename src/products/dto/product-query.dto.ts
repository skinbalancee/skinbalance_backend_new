import { Transform } from 'class-transformer';
import { IsInt, IsOptional, IsString, Max, MaxLength, Min } from 'class-validator';
import { trimString } from '../../common/transformers.js';
import { modelKey, normalizeProblem } from '../../knowledge/skin-labels.js';

const lower = ({ value }: { value: unknown }) =>
  typeof value === 'string' ? value.trim().toLowerCase() : value;

export class ProductQueryDto {
  /** Cari di nama atau merek produk. */
  @IsOptional()
  @Transform(trimString)
  @IsString()
  @MaxLength(100)
  q?: string;

  /** serum, toner, sunscreen, moisturizer, facial wash, cleanser, eksfoliator */
  @IsOptional()
  @Transform(lower)
  @IsString()
  @MaxLength(30)
  type?: string;

  /** Jenis kulit: berminyak, kering, normal, sensitif (huruf besar-kecil bebas). */
  @IsOptional()
  @Transform(lower)
  @IsString()
  @MaxLength(20)
  skinType?: string;

  /** Masalah kulit; boleh "Berjerawat" atau "jerawat". */
  @IsOptional()
  @Transform(({ value }) => {
    const label = normalizeProblem(value);
    return label ? modelKey(label) : lower({ value });
  })
  @IsString()
  @MaxLength(30)
  concern?: string;

  /** Nama bahan aktif, mis. niacinamide. */
  @IsOptional()
  @Transform(lower)
  @IsString()
  @MaxLength(100)
  ingredient?: string;

  @IsOptional()
  @IsInt()
  @Min(1)
  page?: number = 1;

  @IsOptional()
  @IsInt()
  @Min(1)
  @Max(100)
  limit?: number = 20;
}
