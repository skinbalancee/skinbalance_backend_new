import { Column, CreateDateColumn, Entity, Index, JoinColumn, ManyToOne, PrimaryGeneratedColumn } from 'typeorm';
import { User } from '../../users/entities/user.entity.js';

/** Catatan makan: bisa banyak per hari. */
@Entity('diet_logs')
export class DietLog {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Index()
  @Column({ name: 'user_id', type: 'uuid' })
  userId: string;

  @ManyToOne(() => User, { nullable: false, onDelete: 'CASCADE' })
  @JoinColumn({ name: 'user_id' })
  user: User;

  /** YYYY-MM-DD */
  @Index()
  @Column({ type: 'date' })
  date: string;

  /** Sarapan / Makan siang / Makan malam / Camilan */
  @Column({ name: 'meal_time', type: 'varchar', length: 20 })
  mealTime: string;

  @Column({ type: 'varchar', length: 255 })
  note: string;

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}
