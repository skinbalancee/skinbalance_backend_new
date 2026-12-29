import { IsInt, IsNotEmpty, IsOptional, IsUUID, Max, Min } from 'class-validator';

export class ListScansQueryDto {
  @IsOptional()
  @IsInt()
  @Min(1)
  page?: number = 1;

  @IsOptional()
  @IsInt()
  @Min(1)
  @Max(100)
  limit?: number = 50;
}

export class CompareQueryDto {
  @IsUUID()
  @IsNotEmpty()
  beforeId: string;

  @IsUUID()
  @IsNotEmpty()
  afterId: string;
}
