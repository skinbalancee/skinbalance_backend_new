import { Injectable, NotFoundException } from '@nestjs/common';
import { InjectRepository } from '@nestjs/typeorm';
import { Repository } from 'typeorm';
import { UpdateReminderDto } from './dto/update-reminder.dto.js';
import { Reminder } from './entities/reminder.entity.js';

const ALL_DAYS = [1, 2, 3, 4, 5, 6, 7];

/** Pengingat bawaan (sama dengan daftar awal di aplikasi). Urutan array = urutan tampil. */
export const DEFAULT_REMINDERS = [
  { key: 'pagi', title: 'Skincare pagi', subtitle: 'Pembersih, serum, pelembab, tabir surya', weekly: false, hour: 7, minute: 0, days: ALL_DAYS, enabled: true },
  { key: 'malam', title: 'Skincare malam', subtitle: 'Pembersih, serum, pelembab', weekly: false, hour: 20, minute: 0, days: ALL_DAYS, enabled: true },
  { key: 'rutin', title: 'Rutinitas perawatan', subtitle: 'Masker atau eksfoliasi lembut', weekly: true, hour: 19, minute: 0, days: [3, 6], enabled: false },
  { key: 'scan', title: 'Scan ulang mingguan', subtitle: 'Pantau perubahan kulitmu', weekly: true, hour: 9, minute: 0, days: [7], enabled: true },
];

@Injectable()
export class RemindersService {
  constructor(@InjectRepository(Reminder) private readonly reminders: Repository<Reminder>) {}

  /** Membuat pengingat bawaan yang belum ada. Aman dipanggil berulang (dan paralel). */
  async ensureDefaults(userId: string): Promise<void> {
    const existing = await this.reminders.find({ where: { userId }, select: { key: true } });
    const have = new Set(existing.map((r) => r.key));
    const missing = DEFAULT_REMINDERS.filter((d) => !have.has(d.key));
    if (missing.length === 0) return;
    await this.reminders
      .createQueryBuilder()
      .insert()
      .into(Reminder)
      .values(missing.map((d) => ({ ...d, userId })))
      .orIgnore()
      .execute();
  }

  async list(userId: string): Promise<Reminder[]> {
    await this.ensureDefaults(userId);
    const rows = await this.reminders.find({ where: { userId } });
    const order = DEFAULT_REMINDERS.map((d) => d.key);
    return rows.sort((a, b) => order.indexOf(a.key) - order.indexOf(b.key));
  }

  async update(userId: string, id: string, dto: UpdateReminderDto): Promise<Reminder> {
    const reminder = await this.reminders.findOne({ where: { id, userId } });
    if (!reminder) throw new NotFoundException('Pengingat tidak ditemukan');
    if (dto.enabled !== undefined) reminder.enabled = dto.enabled;
    if (dto.hour !== undefined) reminder.hour = dto.hour;
    if (dto.minute !== undefined) reminder.minute = dto.minute;
    if (dto.days !== undefined) reminder.days = [...dto.days].sort((a, b) => a - b);
    return this.reminders.save(reminder);
  }
}
