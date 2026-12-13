import type { JobSummary } from '$lib/api/types';

// ============================
// Types
// ============================

export type PlanStatus = 'idle' | 'checking' | 'ok' | 'error';

// ============================
// Helpers
// ============================

function jobsAheadText(count: number): string {
  return `Waits: ${count} ${count === 1 ? 'job' : 'jobs'} ahead`;
}

// ============================
// Main logic
// ============================

export function queuedAhead(jobs: JobSummary[]): number {
  return jobs.filter((job) => job.status === 'queued').length;
}

export function planSummary(status: PlanStatus, queued: number | null): string {
  if (status === 'checking') return 'Checking...';
  if (status !== 'ok' || queued === null) return '';
  return queued === 0 ? 'Starts now' : jobsAheadText(queued);
}
