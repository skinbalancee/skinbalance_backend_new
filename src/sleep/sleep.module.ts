import { Module } from '@nestjs/common';
import { TypeOrmModule } from '@nestjs/typeorm';
import { SleepLog } from './entities/sleep-log.entity.js';
import { SleepController } from './sleep.controller.js';
import { SleepService } from './sleep.service.js';

@Module({
  imports: [TypeOrmModule.forFeature([SleepLog])],
  controllers: [SleepController],
  providers: [SleepService],
})
export class SleepModule {}
