import { randomUUID } from 'node:crypto';
import { BadRequestException, Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { MulterModule } from '@nestjs/platform-express';
import { TypeOrmModule } from '@nestjs/typeorm';
import { diskStorage } from 'multer';
import { IngredientsModule } from '../ingredients/ingredients.module.js';
import { RecommendationsModule } from '../recommendations/recommendations.module.js';
import { UsersModule } from '../users/users.module.js';
import { Scan } from './entities/scan.entity.js';
import { ScansController } from './scans.controller.js';
import { ScansService } from './scans.service.js';
import { SkinAnalyzerService } from './skin-analyzer.service.js';
import { ALLOWED_MIME, resolveUploadDir } from './upload.util.js';

@Module({
  imports: [
    TypeOrmModule.forFeature([Scan]),
    IngredientsModule,
    RecommendationsModule,
    UsersModule,
    MulterModule.registerAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: (config: ConfigService) => ({
        storage: diskStorage({
          destination: resolveUploadDir(config),
          // nama file acak + ekstensi dari mimetype; nama asli dari klien tidak dipakai
          filename: (_req, file, cb) => cb(null, `${randomUUID()}${ALLOWED_MIME[file.mimetype] ?? ''}`),
        }),
        limits: { fileSize: Number(config.get<string>('MAX_UPLOAD_MB', '5')) * 1024 * 1024, files: 1 },
        fileFilter: (_req, file, cb) => {
          if (ALLOWED_MIME[file.mimetype]) return cb(null, true);
          cb(new BadRequestException('Format foto harus JPEG, PNG, atau WebP'), false);
        },
      }),
    }),
  ],
  controllers: [ScansController],
  providers: [ScansService, SkinAnalyzerService],
  exports: [ScansService],
})
export class ScansModule {}
