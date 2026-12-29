import { Column, Entity, Index, JoinColumn, ManyToOne, PrimaryGeneratedColumn, Unique } from 'typeorm';
import { User } from '../../users/entities/user.entity.js';

/** Pengingat milik user. Empat pengingat bawaan dibuat otomatis (key: pagi, malam, rutin, scan). */
@Entity('reminders')
@Unique(['userId', 'key'])
export class Reminder {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Index()
  @Column({ name: 'user_id', type: 'uuid' })
  userId: string;

  @ManyToOne(() => User, { nullable: false, onDelete: 'CASCADE' })
  @JoinColumn({ name: 'user_id' })
  user: User;

  @Column({ type: 'varchar', length: 20 })
  key: string;

  @Column({ type: 'varchar', length: 100 })
  title: string;

  @Column({ type: 'varchar', length: 200 })
  subtitle: string;

  /** true = pengingat mingguan (memakai `days`), false = harian. */
  @Column({ type: 'boolean', default: false })
  weekly: boolean;

  @Column({ type: 'int' })
  hour: number;

  @Column({ type: 'int' })
  minute: number;

  /** 1 = Senin ... 7 = Minggu. */
  @Column({ type: 'int', array: true })
  days: number[];

  @Column({ type: 'boolean', default: true })
  enabled: boolean;
}
