import { Column, CreateDateColumn, Entity, Index, JoinColumn, ManyToOne, PrimaryGeneratedColumn, Unique } from 'typeorm';
import { User } from '../../users/entities/user.entity.js';

const numeric = {
  to: (value: number) => value,
  from: (value: string | null) => (value === null ? null : parseFloat(value)),
};

/** Catatan tidur harian. Satu user hanya punya satu catatan per tanggal (disimpan ulang = menimpa). */
@Entity('sleep_logs')
@Unique(['userId', 'date'])
export class SleepLog {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Index()
  @Column({ name: 'user_id', type: 'uuid' })
  userId: string;

  @ManyToOne(() => User, { nullable: false, onDelete: 'CASCADE' })
  @JoinColumn({ name: 'user_id' })
  user: User;

  /** YYYY-MM-DD */
  @Column({ type: 'date' })
  date: string;

  @Column({ type: 'numeric', precision: 4, scale: 1, transformer: numeric })
  hours: number;

  /** Kurang / Cukup / Baik */
  @Column({ type: 'varchar', length: 10 })
  quality: string;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}
