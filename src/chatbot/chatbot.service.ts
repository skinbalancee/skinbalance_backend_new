import { Injectable, ServiceUnavailableException } from '@nestjs/common';
import { IngredientsService } from '../ingredients/ingredients.service.js';
import { chatbotReply } from '../knowledge/chatbot-rules.js';
import { selectIngredients } from '../knowledge/select-ingredients.js';
import { ScansService } from '../scans/scans.service.js';
import { modelKey } from '../knowledge/skin-labels.js';
import { ChatbotClientService } from './chatbot-client.service.js';

/** Jawaban dari chatbot-service; bila tidak aktif atau gagal, memakai chatbotReply() berbasis aturan. */
@Injectable()
export class ChatbotService {
  constructor(
    private readonly scans: ScansService,
    private readonly ingredients: IngredientsService,
    private readonly client: ChatbotClientService,
  ) {}

  async reply(userId: string, message: string, room?: string) {
    const latest = await this.scans.latestEntity(userId);
    const answer = await this.client.ask(
      userId,
      message,
      latest
        ? {
            scan_id: latest.id,
            jenis_kulit: latest.skinType.toLowerCase(),
            masalah: latest.problems.map((p) => ({ label: modelKey(p) })),
          }
        : null,
      room,
    );
    if (answer) return { ...answer, source: 'ai' as const };

    const knowledge = await this.ingredients.loadKnowledge();
    const text = chatbotReply({
      message,
      latestScan: latest ? { skinType: latest.skinType, problems: latest.problems, date: latest.createdAt } : null,
      allIngredients: knowledge.all,
      pick: (skinType, problems) => selectIngredients(knowledge.targets, knowledge.all, skinType, problems),
    });
    return { reply: text, needsDoctor: false, disclaimer: '', source: 'rules' as const };
  }

  async rooms(userId: string) {
    const rooms = await this.client.rooms(userId);
    if (!rooms) throw new ServiceUnavailableException('Riwayat chat belum bisa diambil. Coba lagi nanti.');
    return { rooms };
  }

  async history(userId: string, room: string) {
    const messages = await this.client.history(userId, room);
    if (!messages) throw new ServiceUnavailableException('Riwayat chat belum bisa diambil. Coba lagi nanti.');
    return { messages };
  }

  async forget(userId: string, room: string) {
    return { deleted: await this.client.forget(userId, room) };
  }
}
