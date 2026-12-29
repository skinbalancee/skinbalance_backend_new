import { BadRequestException, Body, Controller, Delete, Get, HttpCode, Param, Post } from '@nestjs/common';
import type { PipeTransform } from '@nestjs/common';
import { CurrentUser } from '../common/decorators/current-user.decorator.js';
import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { ChatbotService } from './chatbot.service.js';
import { ChatMessageDto } from './dto/chat-message.dto.js';

/** ID room hanya boleh huruf, angka, _ dan - supaya aman dipakai di alamat chatbot. */
class RoomIdPipe implements PipeTransform<string, string> {
  transform(value: string) {
    if (!/^[A-Za-z0-9_-]{8,64}$/.test(value)) throw new BadRequestException('ID obrolan tidak valid');
    return value;
  }
}

@Controller('chatbot')
export class ChatbotController {
  constructor(private readonly chatbot: ChatbotService) {}

  /** Tanya chatbot skincare (memakai scan terakhir user). */
  @Post()
  @HttpCode(200)
  chat(@CurrentUser() user: AuthUser, @Body() dto: ChatMessageDto) {
    return this.chatbot.reply(user.id, dto.message, dto.sessionId);
  }

  /** Daftar obrolan untuk sidebar riwayat. */
  @Get('rooms')
  rooms(@CurrentUser() user: AuthUser) {
    return this.chatbot.rooms(user.id);
  }

  /** Isi satu obrolan. */
  @Get('rooms/:id')
  history(@CurrentUser() user: AuthUser, @Param('id', RoomIdPipe) id: string) {
    return this.chatbot.history(user.id, id);
  }

  /** Hapus satu obrolan secara permanen. */
  @Delete('rooms/:id')
  forget(@CurrentUser() user: AuthUser, @Param('id', RoomIdPipe) id: string) {
    return this.chatbot.forget(user.id, id);
  }
}
