export interface ComparableScan {
  skinType: string;
  problems: string[];
}

export interface ScanComparison {
  skinTypeChanged: boolean;
  /** Masalah yang ada di "before" dan sudah tidak ada di "after". */
  resolvedProblems: string[];
  /** Masalah yang baru muncul di "after". */
  newProblems: string[];
  /** Masalah yang masih ada di keduanya. */
  remainingProblems: string[];
  problemCountBefore: number;
  problemCountAfter: number;
  /** Berdasarkan jumlah masalah: improved (berkurang), worsened (bertambah), unchanged. */
  trend: 'improved' | 'worsened' | 'unchanged';
}

export function compareScans(before: ComparableScan, after: ComparableScan): ScanComparison {
  const b = new Set(before.problems);
  const a = new Set(after.problems);
  const resolvedProblems = before.problems.filter((p) => !a.has(p));
  const newProblems = after.problems.filter((p) => !b.has(p));
  const remainingProblems = after.problems.filter((p) => b.has(p));
  const trend =
    after.problems.length < before.problems.length
      ? 'improved'
      : after.problems.length > before.problems.length
        ? 'worsened'
        : 'unchanged';
  return {
    skinTypeChanged: before.skinType !== after.skinType,
    resolvedProblems,
    newProblems,
    remainingProblems,
    problemCountBefore: before.problems.length,
    problemCountAfter: after.problems.length,
    trend,
  };
}
