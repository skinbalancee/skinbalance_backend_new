import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { WaterLog } from './entities/water-log.entity.js';
import { WaterController } from './water.controller.js';
import { WaterService } from './water.service.js';

@Module({
  imports: [TypeOrmModule.forFeature([WaterLog])],
  controllers: [WaterController],
  providers: [WaterService],
})
export class WaterModule {}
