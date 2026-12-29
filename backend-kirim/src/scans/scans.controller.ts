import {
  Body,
  Controller,
  Delete,
  Get,
  HttpCode,
  Param,
  ParseUUIDPipe,
  Post,
  Query,
  Res,
  UploadedFile,
  UseInterceptors,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import type { Response } from 'express';
import { CurrentUser } from '../common/decorators/current-user.decorator.js';
import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { TopKQueryDto } from '../recommendations/dto/recommend-query.dto.js';
import { CreateScanDto } from './dto/create-scan.dto.js';
import { CompareQueryDto, ListScansQueryDto } from './dto/scan-query.dto.js';
import { ScansService } from './scans.service.js';

@Controller('scans')
export class ScansController {
  constructor(private readonly scans: ScansService) {}

  /**
   * Scan baru (layar Kamera -> Hasil analisis). multipart/form-data:
   *   image : file foto wajah (JPEG/PNG/WebP, opsional kecuali model aktif)
   *   age   : usia (opsional)
   */
  @Post()
  @UseInterceptors(FileInterceptor('image'))
  create(
    @CurrentUser() user: AuthUser,
    @Body() dto: CreateScanDto,
    @UploadedFile() image?: Express.Multer.File,
  ) {
    return this.scans.create(user.id, dto, image);
  }

  /** Riwayat scan, terbaru lebih dulu (layar Riwayat). */
  @Get()
  list(@CurrentUser() user: AuthUser, @Query() query: ListScansQueryDto) {
    return this.scans.list(user.id, query.page, query.limit);
  }

  /** Scan terakhir lengkap dengan bahan aktifnya (Beranda). Null bila belum pernah scan. */
  @Get('latest')
  latest(@CurrentUser() user: AuthUser) {
    return this.scans.latest(user.id);
  }

  /** Bandingkan dua scan (layar Before-After). */
  @Get('compare')
  compare(@CurrentUser() user: AuthUser, @Query() query: CompareQueryDto) {
    return this.scans.compare(user.id, query.beforeId, query.afterId);
  }

  @Get(':id')
  findOne(@CurrentUser() user: AuthUser, @Param('id', ParseUUIDPipe) id: string) {
    return this.scans.findOne(user.id, id);
  }

  /** Rekomendasi produk berdasarkan hasil scan ini. */
  @Get(':id/recommendations')
  recommendations(
    @CurrentUser() user: AuthUser,
    @Param('id', ParseUUIDPipe) id: string,
    @Query() query: TopKQueryDto,
  ) {
    return this.scans.recommendationsFor(user.id, id, query.topK);
  }

  /** Foto scan. Butuh token, hanya pemiliknya yang bisa melihat. */
  @Get(':id/image')
  async image(
    @CurrentUser() user: AuthUser,
    @Param('id', ParseUUIDPipe) id: string,
    @Res() res: Response,
  ) {
    const path = await this.scans.imagePath(user.id, id);
    res.setHeader('Cache-Control', 'private, max-age=3600');
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.sendFile(path);
  }

  @Delete(':id')
  @HttpCode(204)
  async remove(@CurrentUser() user: AuthUser, @Param('id', ParseUUIDPipe) id: string): Promise<void> {
    await this.scans.remove(user.id, id);
  }
}
