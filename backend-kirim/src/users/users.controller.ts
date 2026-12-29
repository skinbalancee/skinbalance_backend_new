import { Body, Controller, Get, Patch } from '@nestjs/common';
import { CurrentUser } from '../common/decorators/current-user.decorator.js';
import type { AuthUser } from '../common/decorators/current-user.decorator.js';
import { UpdateProfileDto } from './dto/update-profile.dto.js';
import { toUserView } from './user.view.js';
import { UsersService } from './users.service.js';

@Controller('users')
export class UsersController {
  constructor(private readonly users: UsersService) {}

  /** Profil user yang sedang login. */
  @Get('me')
  async me(@CurrentUser() auth: AuthUser) {
    return toUserView(await this.users.findById(auth.id));
  }

  /** Ubah nama, email, usia, atau jenis kelamin (layar Profil dan Lengkapi profil). */
  @Patch('me')
  async update(@CurrentUser() auth: AuthUser, @Body() dto: UpdateProfileDto) {
    return toUserView(await this.users.updateProfile(auth.id, dto));
  }
}
