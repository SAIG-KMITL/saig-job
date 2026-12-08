export const METER_WARN_RATIO = 0.8;
export const METER_DANGER_RATIO = 0.95;

export type MeterLevel = 'normal' | 'warn' | 'danger';

export function meterRatio(value: number, max: number): number {
  if (max <= 0) return 0;
  return Math.min(1, Math.max(0, value / max));
}

export function meterLevel(value: number, max: number): MeterLevel {
  const ratio = meterRatio(value, max);
  if (ratio >= METER_DANGER_RATIO) return 'danger';
  if (ratio >= METER_WARN_RATIO) return 'warn';
  return 'normal';
}
