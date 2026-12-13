import type { JobSummary } from '$lib/api/types';

// ============================
// Config
// ============================

const ROW_ONLY_KEYS: ReadonlySet<string> = new Set([
  'id',
  'owner',
  'status',
  'container_id',
  'exit_code',
  'submitted_at',
  'started_at',
  'finished_at',
  'error',
]);

// ============================
// Types
// ============================

export interface JobRow extends JobSummary {
  submitted_at: number;
  container_id: string | null;
  error: string | null;
  cpus: number;
  mem_gb: number;
  timeout_s: number;
  workdir: string;
  command?: string;
  notebook?: string;
  mounts: unknown[];
  env: Record<string, string>;
}

// ============================
// Main logic
// ============================

export function specOf(job: JobRow): Record<string, unknown> {
  return Object.fromEntries(Object.entries(job).filter(([key]) => !ROW_ONLY_KEYS.has(key)));
}

export function logFileName(job: Pick<JobRow, 'id' | 'name'>): string {
  return `job-${job.id}-${job.name}`;
}

export function endLine(status: string, exitCode: number | null): string {
  return exitCode === null ? `Job ${status}` : `Job ${status} (exit ${exitCode})`;
}
