import { Transform } from 'class-transformer';
import { IsArray, IsIn, IsInt, IsOptional, Max, Min } from 'class-validator';
import { toProblemList, toSkinType } from '../../common/transformers.js';
import { SKIN_PROBLEMS, SKIN_TYPES } from '../../knowledge/skin-labels.js';

export class IngredientRecommendQueryDto {
  @IsOptional()
  @Transform(toSkinType)
  @IsIn(SKIN_TYPES)
  skinType?: string;

  /** Dipisah koma: problems=Berjerawat,Pori besar */
  @IsOptional()
  @Transform(toProblemList)
  @IsArray()
  @IsIn(SKIN_PROBLEMS, { each: true })
  problems?: string[];

  @IsOptional()
  @IsInt()
  @Min(10)
  @Max(90)
  age?: number;
}
