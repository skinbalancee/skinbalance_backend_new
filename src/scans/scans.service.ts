import { BadRequestException, Injectable, NotFoundException } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { InjectRepository } from '@nestjs/typeorm';
import { unlink } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { Repository } from 'typeorm';
import { IngredientsService } from '../ingredients/ingredients.service.js';
import { compareScans } from '../knowledge/compare-scans.js';
import { ageNote } from '../knowledge/select-ingredients.js';
import { PROBLEM_DESCRIPTION, SKIN_TYPE_DESCRIPTION } from '../knowledge/skin-labels.js';
import type { SkinProblem, SkinType } from '../knowledge/skin-labels.js';
import { RecommendationsService } from '../recommendations/recommendations.service.js';
import { UsersService } from '../users/users.service.js';
import { CreateScanDto } from './dto/create-scan.dto.js';
import { Scan } from './entities/scan.entity.js';
import { SkinAnalyzerService } from './skin-analyzer.service.js';
import { detectImageType, resolveUploadDir } from './upload.util.js';

@Injectable()
export class ScansService {
  private readonly uploadDir: string;

  constructor(
    @InjectRepository(Scan) private readonly scans: Repository<Scan>,
    private readonly analyzer: SkinAnalyzerService,
    private readonly ingredients: IngredientsService,
    private readonly recommendations: RecommendationsService,
    private readonly users: UsersService,
    config: ConfigService,
  ) {
    this.uploadDir = resolveUploadDir(config);
  }

  // ---------- bentuk respons ----------

  toListItem(s: Scan) {
    return {
      id: s.id,
      date: s.createdAt,
      skinType: s.skinType,
      problems: s.problems,
      summary: [s.skinType, ...s.problems].join(', '),
      age: s.age,
      imageUrl: s.imageFile ? `/scans/${s.id}/image` : null,
      analyzer: s.analyzer,
    };
  }

  async toDetail(s: Scan) {
    const { ingredients } = await this.ingredients.recommendWithNote(s.skinType, s.problems);
    return {
      ...this.toListItem(s),
      skinTypeDescription: SKIN_TYPE_DESCRIPTION[s.skinType as SkinType] ?? '',
      problemInfo: s.problems.map((name) => ({
        name,
        description: PROBLEM_DESCRIPTION[name as SkinProblem] ?? '',
      })),
      ingredients,
      ageNote: ageNote(s.age),
    };
  }

  // ---------- operasi ----------

  async create(userId: string, dto: CreateScanDto, file?: Express.Multer.File) {
    try {
      if (file && detectImageType(file.path) === null) {
        throw new BadRequestException('File bukan gambar yang valid (JPEG, PNG, atau WebP).');
      }
      const user = await this.users.findById(userId);
      const previous = await this.scans.count({ where: { userId } });
      const result = await this.analyzer.analyze(file, previous);
      const scan = await this.scans.save(
        this.scans.create({
          userId,
          skinType: result.skinType,
          problems: result.problems,
          age: dto.age ?? user.age,
          imageFile: file?.filename ?? null,
          analyzer: result.analyzer,
        }),
      );
      return await this.toDetail(scan);
    } catch (e) {
      if (file) await this.removeFile(file.filename);
      throw e;
    }
  }

  async list(userId: string, page = 1, limit = 50) {
    const [rows, total] = await this.scans.findAndCount({
      where: { userId },
      order: { createdAt: 'DESC' },
      skip: (page - 1) * limit,
      take: limit,
    });
    return { items: rows.map((s) => this.toListItem(s)), total, page, limit };
  }

  /** Scan terbaru milik user, atau null bila belum pernah scan. */
  latestEntity(userId: string): Promise<Scan | null> {
    return this.scans.findOne({ where: { userId }, order: { createdAt: 'DESC' } });
  }

  async latest(userId: string) {
    const scan = await this.latestEntity(userId);
    return scan ? this.toDetail(scan) : null;
  }

  private async findOwned(userId: string, id: string): Promise<Scan> {
    const scan = await this.scans.findOne({ where: { id, userId } });
    if (!scan) throw new NotFoundException('Scan tidak ditemukan');
    return scan;
  }

  async findOne(userId: string, id: string) {
    return this.toDetail(await this.findOwned(userId, id));
  }

  async recommendationsFor(userId: string, id: string, topK?: number) {
    const scan = await this.findOwned(userId, id);
    return this.recommendations.recommend(scan.skinType, scan.problems, topK);
  }

  async compare(userId: string, beforeId: string, afterId: string) {
    if (beforeId === afterId) {
      throw new BadRequestException('Pilih dua scan yang berbeda untuk dibandingkan');
    }
    const [before, after] = await Promise.all([
      this.findOwned(userId, beforeId),
      this.findOwned(userId, afterId),
    ]);
    return {
      before: this.toListItem(before),
      after: this.toListItem(after),
      comparison: compareScans(before, after),
    };
  }

  async imagePath(userId: string, id: string): Promise<string> {
    const scan = await this.findOwned(userId, id);
    if (!scan.imageFile) throw new NotFoundException('Scan ini tidak punya foto');
    const path = join(this.uploadDir, scan.imageFile);
    if (!existsSync(path)) throw new NotFoundException('File foto tidak ditemukan');
    return path;
  }

  async remove(userId: string, id: string): Promise<void> {
    const scan = await this.findOwned(userId, id);
    await this.scans.remove(scan);
    if (scan.imageFile) await this.removeFile(scan.imageFile);
  }

  private async removeFile(filename: string): Promise<void> {
    try {
      await unlink(join(this.uploadDir, filename));
    } catch {
      // file sudah tidak ada: tidak masalah
    }
  }
}
