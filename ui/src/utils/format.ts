import type { JobSummary } from '$lib/api/types';

const SECONDS_PER_MINUTE = 60;
const SECONDS_PER_HOUR = 3600;
export const EMPTY_VALUE = '–';

export function formatGb(value: number): string {
  return `${value.toFixed(1)} GB`;
}

function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

export function formatClock(unixSeconds: number): string {
  const date = new Date(unixSeconds * 1000);
  return `${pad2(date.getHours())}:${pad2(date.getMinutes())}`;
}

export function formatDuration(seconds: number | null): string {
  if (seconds === null || seconds < 0) return EMPTY_VALUE;
  const hours = Math.floor(seconds / SECONDS_PER_HOUR);
  const minutes = Math.floor((seconds % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE);
  if (hours > 0) return `${hours}h ${pad2(minutes)}m`;
  if (minutes > 0) return `${minutes}m ${pad2(Math.floor(seconds % SECONDS_PER_MINUTE))}s`;
  return `${Math.floor(seconds)}s`;
}

export function jobDurationS(job: JobSummary, nowS: number): number | null {
  if (job.started_at === null) return null;
  return (job.finished_at ?? nowS) - job.started_at;
}

export function nowSeconds(): number {
  return Date.now() / 1000;
}
