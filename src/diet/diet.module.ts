import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { DietController } from './diet.controller.js';
import { DietService } from './diet.service.js';
import { DietLog } from './entities/diet-log.entity.js';

@Module({
  imports: [TypeOrmModule.forFeature([DietLog])],
  controllers: [DietController],
  providers: [DietService],
})
export class DietModule {}
