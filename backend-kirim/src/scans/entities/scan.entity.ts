import { Column, CreateDateColumn, Entity, Index, JoinColumn, ManyToOne, PrimaryGeneratedColumn } from 'typeorm';
import { User } from '../../users/entities/user.entity.js';

/** Satu kali scan wajah: hasil analisis (jenis kulit + masalah) beserta foto (opsional). */
@Entity('scans')
export class Scan {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Index()
  @Column({ name: 'user_id', type: 'uuid' })
  userId: string;

  @ManyToOne(() => User, { nullable: false, onDelete: 'CASCADE' })
  @JoinColumn({ name: 'user_id' })
  user: User;

  /** Label tampilan, mis. "Berminyak" (lihat knowledge/skin-labels.ts). */
  @Column({ name: 'skin_type', type: 'varchar', length: 20 })
  skinType: string;

  /** Label tampilan, mis. ["Berjerawat", "Pori besar"]. Boleh kosong. */
  @Column({ type: 'text', array: true, default: () => "'{}'" })
  problems: string[];

  @Column({ type: 'int', nullable: true })
  age: number | null;

  /** Nama file di folder upload (bukan path). Diakses lewat GET /scans/:id/image. */
  @Column({ name: 'image_file', type: 'varchar', length: 100, nullable: true })
  imageFile: string | null;

  /** Siapa yang menghasilkan analisis: "mock" (contoh) atau "ml" (model sungguhan). */
  @Column({ type: 'varchar', length: 20, default: 'mock' })
  analyzer: string;

  @Index()
  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;
}
