import { IsInt, IsOptional, Max, Min } from 'class-validator';

/** Field teks pada multipart/form-data untuk POST /scans (foto dikirim di field "image"). */
export class CreateScanDto {
  /** Usia saat scan (10-90). Bila kosong dipakai usia dari profil. */
  @IsOptional()
  @IsInt()
  @Min(10)
  @Max(90)
  age?: number;
}
