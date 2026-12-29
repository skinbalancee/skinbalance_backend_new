import { mkdirSync, openSync, readSync, closeSync } from 'node:fs';
import { resolve } from 'node:path';
import type { ConfigService } from '@nestjs/config';

export const ALLOWED_MIME: Record<string, string> = {
  'image/jpeg': '.jpg',
  'image/png': '.png',
  'image/webp': '.webp',
};

/** Folder penyimpanan foto scan (UPLOAD_DIR, relatif terhadap folder proyek). Dibuat bila belum ada. */
export function resolveUploadDir(config: ConfigService): string {
  const dir = resolve(process.cwd(), config.get<string>('UPLOAD_DIR', 'uploads'));
  mkdirSync(dir, { recursive: true });
  return dir;
}

export type DetectedImage = 'image/jpeg' | 'image/png' | 'image/webp';

/** Mengenali jenis gambar dari byte pertama file (bukan dari klaim klien). */
export function detectImageType(path: string): DetectedImage | null {
  const fd = openSync(path, 'r');
  try {
    const buf = Buffer.alloc(12);
    readSync(fd, buf, 0, 12, 0);
    if (buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) return 'image/jpeg';
    if (buf.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) {
      return 'image/png';
    }
    if (buf.subarray(0, 4).toString('ascii') === 'RIFF' && buf.subarray(8, 12).toString('ascii') === 'WEBP') {
      return 'image/webp';
    }
    return null;
  } finally {
    closeSync(fd);
  }
}
