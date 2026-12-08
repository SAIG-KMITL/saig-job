// ============================
// Config
// ============================
export const CHART_HEIGHT = 240;
export const CHART_PAD = { top: 12, right: 12, bottom: 28, left: 52 };

// ============================
// Types
// ============================
export interface ChartPoint {
  t: number;
  value: number;
}

export interface Range {
  min: number;
  max: number;
}

export interface Frame {
  width: number;
}

// ============================
// Helpers
// ============================
function clamp01(ratio: number): number {
  return Math.min(1, Math.max(0, ratio));
}

export function innerWidth(frame: Frame): number {
  return Math.max(0, frame.width - CHART_PAD.left - CHART_PAD.right);
}

export function innerHeight(): number {
  return CHART_HEIGHT - CHART_PAD.top - CHART_PAD.bottom;
}

export function scaleX(t: number, range: Range, frame: Frame): number {
  const span = range.max - range.min || 1;
  return CHART_PAD.left + ((t - range.min) / span) * innerWidth(frame);
}

export function timeAt(x: number, range: Range, frame: Frame): number {
  const width = innerWidth(frame) || 1;
  return range.min + ((x - CHART_PAD.left) / width) * (range.max - range.min);
}

export function scaleY(value: number, max: number): number {
  const ratio = max > 0 ? clamp01(value / max) : 0;
  return CHART_PAD.top + (1 - ratio) * innerHeight();
}

export function ticksEvery(range: Range, step: number): number[] {
  const ticks: number[] = [];
  for (let t = Math.ceil(range.min / step) * step; t <= range.max; t += step) ticks.push(t);
  return ticks;
}

export function yTicks(max: number, count: number): number[] {
  return Array.from({ length: count + 1 }, (_, index) => (max * index) / count);
}

export function nearestPoint(points: ChartPoint[], t: number): ChartPoint | null {
  let best: ChartPoint | null = null;
  for (const point of points) {
    if (best === null || Math.abs(point.t - t) < Math.abs(best.t - t)) best = point;
  }
  return best;
}

export function linePath(points: ChartPoint[], range: Range, max: number, frame: Frame): string {
  return points
    .map((point, index) => {
      const command = index === 0 ? 'M' : 'L';
      return `${command}${scaleX(point.t, range, frame).toFixed(1)},${scaleY(point.value, max).toFixed(1)}`;
    })
    .join(' ');
}

export function areaPath(points: ChartPoint[], range: Range, max: number, frame: Frame): string {
  if (points.length === 0) return '';
  const baseline = CHART_PAD.top + innerHeight();
  const first = scaleX(points[0].t, range, frame).toFixed(1);
  const last = scaleX(points[points.length - 1].t, range, frame).toFixed(1);
  return `${linePath(points, range, max, frame)} L${last},${baseline} L${first},${baseline} Z`;
}
