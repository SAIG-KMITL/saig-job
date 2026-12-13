import type { JobSummary, JobStatus, Tab } from '$lib/api/types';

// ============================
// Config
// ============================
export const ADMIN_TABS: Tab[] = [
  { id: 'jobs', label: 'All jobs' },
  { id: 'users', label: 'Users' },
  { id: 'system', label: 'System' },
];
export const ACTIVE_STATUSES: JobStatus[] = ['queued', 'running'];

// ============================
// Types
// ============================
export interface UserRow {
  owner: string;
  running: number;
  queued: number;
  vram: number;
}

// ============================
// Helpers
// ============================
export function isActive(job: JobSummary): boolean {
  return ACTIVE_STATUSES.includes(job.status);
}

export function userRows(jobs: JobSummary[]): UserRow[] {
  const byOwner = new Map<string, UserRow>();
  for (const job of jobs) {
    const row = byOwner.get(job.owner) ?? { owner: job.owner, running: 0, queued: 0, vram: 0 };
    if (job.status === 'running') {
      row.running += 1;
      row.vram += job.vram;
    } else if (job.status === 'queued') {
      row.queued += 1;
    }
    byOwner.set(job.owner, row);
  }
  return [...byOwner.values()].sort((a, b) => a.owner.localeCompare(b.owner));
}
