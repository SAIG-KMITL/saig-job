import type { Range } from '$lib/utils/chart';
import type { JobSummary } from '$lib/api/types';

// ============================
// Config
// ============================
export const RECENT_JOB_COUNT = 10;
export const HISTORY_WINDOW_S = 3600;
export const HISTORY_TICK_S = 600;

// ============================
// Helpers
// ============================
export function recentJobs(jobs: JobSummary[], count: number = RECENT_JOB_COUNT): JobSummary[] {
  return [...jobs].sort((a, b) => b.id - a.id).slice(0, count);
}

export function runningVram(jobs: JobSummary[]): number {
  return jobs.filter((job) => job.status === 'running').reduce((sum, job) => sum + job.vram, 0);
}

export function historyRange(nowS: number): Range {
  return { min: nowS - HISTORY_WINDOW_S, max: nowS };
}
