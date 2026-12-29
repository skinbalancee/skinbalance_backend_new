import { normalizeProblem, normalizeSkinType } from '../knowledge/skin-labels.js';

type TransformParams = { value: unknown };

/** "berminyak" -> "Berminyak". Nilai tak dikenal dibiarkan agar ditolak oleh @IsIn. */
export const toSkinType = ({ value }: TransformParams) => normalizeSkinType(value) ?? value;

/**
 * Query "problems=Berjerawat,Pori besar" (atau problems=a&problems=b) -> array label tampilan.
 * Kunci model seperti "jerawat" ikut dikenali. Nilai tak dikenal dibiarkan agar ditolak oleh @IsIn.
 */
export const toProblemList = ({ value }: TransformParams) => {
  if (value === undefined || value === null) return undefined;
  const raw = Array.isArray(value) ? value : typeof value === 'string' ? value.split(',') : [value];
  const cleaned = raw
    .map((v) => (typeof v === 'string' ? v.trim() : v))
    .filter((v) => v !== '')
    .map((v) => normalizeProblem(v) ?? v);
  return [...new Set(cleaned)];
};

export const trimString = ({ value }: TransformParams) =>
  typeof value === 'string' ? value.trim() : value;
