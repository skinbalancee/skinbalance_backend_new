import { Controller, Get } from '@nestjs/common';
import { Public } from './common/decorators/public.decorator.js';

@Controller()
export class AppController {
  /** Cek aplikasi hidup (tanpa token). */
  @Public()
  @Get()
  health() {
    return { name: 'SkinBalance API', status: 'ok', time: new Date().toISOString() };
  }
}
