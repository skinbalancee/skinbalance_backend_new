import { Transform } from 'class-transformer';
import { IsNotEmpty, IsOptional, IsString, Matches, MaxLength } from 'class-validator';
import { trimString } from '../../common/transformers.js';

export class ChatMessageDto {
  @Transform(trimString)
  @IsString()
  @IsNotEmpty({ message: 'Pesan tidak boleh kosong' })
  @MaxLength(500)
  message: string;

  /** Kosong = obrolan baru */
  @IsOptional()
  @Matches(/^[A-Za-z0-9_-]{8,64}$/)
  sessionId?: string;
}
