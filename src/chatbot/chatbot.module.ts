import { Module } from '@nestjs/common';
import { IngredientsModule } from '../ingredients/ingredients.module.js';
import { ScansModule } from '../scans/scans.module.js';
import { ChatbotClientService } from './chatbot-client.service.js';
import { ChatbotController } from './chatbot.controller.js';
import { ChatbotService } from './chatbot.service.js';

@Module({
  imports: [ScansModule, IngredientsModule],
  controllers: [ChatbotController],
  providers: [ChatbotService, ChatbotClientService],
})
export class ChatbotModule {}
