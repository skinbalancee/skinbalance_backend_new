import { Injectable } from '@nestjs/common';
import { IngredientsService } from '../ingredients/ingredients.service.js';
import { chatbotReply } from '../knowledge/chatbot-rules.js';
import { selectIngredients } from '../knowledge/select-ingredients.js';
import { ScansService } from '../scans/scans.service.js';

/** Titik sambung model percakapan: ganti pemanggilan chatbotReply() bila model NLP sudah ada. */
@Injectable()
export class ChatbotService {
  constructor(
    private readonly scans: ScansService,
    private readonly ingredients: IngredientsService,
  ) {}

  async reply(userId: string, message: string) {
    const [latest, knowledge] = await Promise.all([
      this.scans.latestEntity(userId),
      this.ingredients.loadKnowledge(),
    ]);
    const text = chatbotReply({
      message,
      latestScan: latest ? { skinType: latest.skinType, problems: latest.problems, date: latest.createdAt } : null,
      allIngredients: knowledge.all,
      pick: (skinType, problems) => selectIngredients(knowledge.targets, knowledge.all, skinType, problems),
    });
    return { reply: text };
  }
}
