import {
  BadGatewayException,
  BadRequestException,
  Injectable,
  Logger,
  UnprocessableEntityException,
} from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { readFile } from 'node:fs/promises';
import {
  normalizeProblem,
  normalizeSkinType,
} from '../knowledge/skin-labels.js';
import type { SkinProblem, SkinType } from '../knowledge/skin-labels.js';

export interface AnalysisResult {
  skinType: SkinType;
  problems: SkinProblem[];
  /** "mock" = hasil contoh, "ml" = hasil model sungguhan */
  analyzer: 'mock' | 'ml';
}

// Hasil contoh yang sama dengan _samples di skin_analysis_screen.dart, dipakai bergantian per scan.
const MOCK_SAMPLES: { skinType: SkinType; problems: SkinProblem[] }[] = [
  { skinType: 'Berminyak', problems: ['Berjerawat', 'Pori besar'] },
  { skinType: 'Berminyak', problems: ['Pori besar'] },
  { skinType: 'Normal', problems: ['Kusam', 'Dehidrasi'] },
  { skinType: 'Sensitif', problems: ['Iritasi'] },
];

/**
- TITIK SAMBUNG MODEL SCAN.
 *
- - ML_SCAN_URL kosong  -> hasil contoh (mock), cukup untuk menjalankan seluruh alur aplikasi.
- - ML_SCAN_URL terisi  -> foto dikirim ke layanan model Anda:
-       POST {ML_SCAN_URL}   multipart/form-data, field "image" (file)
-       (opsional) header Authorization: Bearer {ML_SCAN_TOKEN}
-   dan layanan itu menjawab JSON:
-       { "skin_type": "Berminyak", "problems": ["Berjerawat", "Pori besar"] }
-   Nama jenis kulit/masalah boleh berupa label tampilan ("Berjerawat") atau kunci model ("jerawat").
 */
@Injectable()
export class SkinAnalyzerService {
  private readonly logger = new Logger(SkinAnalyzerService.name);

  constructor(private readonly config: ConfigService) {}

  get mode(): 'mock' | 'ml' {
    return this.config.get<string>('ML_SCAN_URL') ? 'ml' : 'mock';
  }

  async analyze(file: Express.Multer.File | undefined, previousScanCount: number): Promise<AnalysisResult> {
    if (this.mode === 'mock') {
      const sample = MOCK_SAMPLES[previousScanCount % MOCK_SAMPLES.length];
      return { skinType: sample.skinType, problems: [...sample.problems], analyzer: 'mock' };
    }
    if (!file) {
      throw new BadRequestException('Foto wajah wajib dikirim (field "image") karena analisis memakai model.');
    }
    return this.callModel(file);
  }

  private async callModel(file: Express.Multer.File): Promise<AnalysisResult> {
    const url = this.config.getOrThrow<string>('ML_SCAN_URL');
    const token = this.config.get<string>('ML_SCAN_TOKEN');
    const timeoutMs = Number(this.config.get<string>('ML_SCAN_TIMEOUT_MS', '15000'));

    const form = new FormData();
    form.append('image', new Blob([await readFile(file.path)], { type: file.mimetype }), file.filename);

    let body: Record<string, unknown>;
    try {
      const res = await fetch(url, {
        method: 'POST',
        body: form,
        headers: token ? { Authorization: `Bearer ${token}` } : undefined,
        signal: AbortSignal.timeout(timeoutMs),
      });
      if (!res.ok) {
        if (res.status === 422) {
          const errBody = (await res.json().catch(() => ({}))) as { detail?: string };
          const message = errBody?.detail ?? 'Wajah tidak terdeteksi.';
          throw new UnprocessableEntityException(message);
        }
        this.logger.error(`Layanan model menjawab ${res.status}`);
        throw new BadGatewayException('Layanan analisis kulit sedang bermasalah. Coba lagi nanti.');
      }
      body = (await res.json()) as Record<string, unknown>;
    } catch (e) {
      if (e instanceof BadGatewayException || e instanceof UnprocessableEntityException) {
        throw e;
      }
      this.logger.error(`Gagal menghubungi layanan model: ${(e as Error).message}`);
      throw new BadGatewayException('Layanan analisis kulit tidak dapat dihubungi. Coba lagi nanti.');
    }

    const skinType = normalizeSkinType(body.skin_type ?? body.skinType);
    const rawProblems = body.problems ?? body.masalah;
    if (!skinType || !Array.isArray(rawProblems)) {
      this.logger.error(`Respons model tidak sesuai kontrak: ${JSON.stringify(body).slice(0, 300)}`);
      throw new BadGatewayException('Respons layanan analisis kulit tidak valid.');
    }
    const problems = [...new Set(rawProblems.map((p) => normalizeProblem(p)))].filter(
      (p): p is SkinProblem => p !== undefined,
    );
    if (problems.length !== new Set(rawProblems).size) {
      this.logger.warn(`Sebagian label masalah dari model tidak dikenal dan dilewati: ${JSON.stringify(rawProblems)}`);
    }
    return { skinType, problems, analyzer: 'ml' };
  }
}