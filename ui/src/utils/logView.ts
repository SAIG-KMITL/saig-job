// ============================
// Config
// ============================

export const BOTTOM_THRESHOLD_PX = 24;

// ============================
// Types
// ============================

export interface ScrollMetrics {
  scrollTop: number;
  clientHeight: number;
  scrollHeight: number;
}

// ============================
// Main logic
// ============================

export function isNearBottom(metrics: ScrollMetrics, threshold: number = BOTTOM_THRESHOLD_PX): boolean {
  return metrics.scrollHeight - metrics.scrollTop - metrics.clientHeight <= threshold;
}

export function downloadName(base: string): string {
  const safe = base.replace(/[^A-Za-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '');
  return safe === '' ? 'log.txt' : `${safe}.txt`;
}
