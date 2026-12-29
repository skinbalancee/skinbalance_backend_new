import { ConflictException, Injectable, UnauthorizedException } from '@nestjs/common';
import { JwtService } from '@nestjs/jwt';
import { InjectRepository } from '@nestjs/typeorm';
import bcrypt from 'bcryptjs';
import { Repository } from 'typeorm';
import { RemindersService } from '../reminders/reminders.service.js';
import { User } from '../users/entities/user.entity.js';
import { toUserView } from '../users/user.view.js';
import { LoginDto } from './dto/login.dto.js';
import { RegisterDto } from './dto/register.dto.js';

const BCRYPT_ROUNDS = 10;
// Dipakai saat email tidak terdaftar, supaya waktu respons login tidak membocorkan email mana yang ada.
const DUMMY_HASH = bcrypt.hashSync('kata-sandi-palsu-untuk-penyamaran-waktu', BCRYPT_ROUNDS);

@Injectable()
export class AuthService {
  constructor(
    @InjectRepository(User) private readonly users: Repository<User>,
    private readonly jwt: JwtService,
    private readonly reminders: RemindersService,
  ) {}

  async register(dto: RegisterDto) {
    if (await this.users.exists({ where: { email: dto.email } })) {
      throw new ConflictException('Email sudah terdaftar');
    }
    const user = this.users.create({
      name: dto.name,
      email: dto.email,
      passwordHash: await bcrypt.hash(dto.password, BCRYPT_ROUNDS),
      age: null,
      gender: null,
    });
    let saved: User;
    try {
      saved = await this.users.save(user);
    } catch (e) {
      // dua permintaan register bersamaan dengan email yang sama
      const err = e as { code?: string; driverError?: { code?: string } };
      if ((err.driverError?.code ?? err.code) === '23505') {
        throw new ConflictException('Email sudah terdaftar');
      }
      throw e;
    }
    await this.reminders.ensureDefaults(saved.id);
    return this.issueToken(saved);
  }

  async login(dto: LoginDto) {
    const user = await this.users
      .createQueryBuilder('u')
      .addSelect('u.passwordHash')
      .where('u.email = :email', { email: dto.email })
      .getOne();
    const ok = await bcrypt.compare(dto.password, user?.passwordHash ?? DUMMY_HASH);
    if (!user || !ok) {
      throw new UnauthorizedException('Email atau kata sandi salah');
    }
    return this.issueToken(user);
  }

  private async issueToken(user: User) {
    const accessToken = await this.jwt.signAsync({ sub: user.id, email: user.email });
    return { user: toUserView(user), accessToken, tokenType: 'Bearer' };
  }
}
