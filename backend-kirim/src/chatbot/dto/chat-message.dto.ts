import { Transform } from 'class-transformer';
import { IsNotEmpty, IsString, MaxLength } from 'class-validator';
import { trimString } from '../../common/transformers.js';

export class ChatMessageDto {
  @Transform(trimString)
  @IsString()
  @IsNotEmpty({ message: 'Pesan tidak boleh kosong' })
  @MaxLength(500)
  message: string;
}
