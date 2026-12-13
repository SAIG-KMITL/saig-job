import type { Column, JobStatus, JobSummary } from '$lib/api/types';

// ============================
// Config
// ============================

export const ACTIVE_STATUSES: ReadonlySet<JobStatus> = new Set(['queued', 'running']);
const STOPPED_STATUSES: ReadonlySet<JobStatus> = new Set(['cancelled', 'killed', 'timeout']);

// ============================
// Types
// ============================

export type StatusChip = 'all' | 'queued' | 'running' | 'done' | 'failed' | 'stopped';

export interface StatusChipDef {
  id: StatusChip;
  label: string;
}

export interface JobFilter {
  q: string;
  chip: StatusChip;
}

export const STATUS_CHIPS: StatusChipDef[] = [
  { id: 'all', label: 'All' },
  { id: 'running', label: 'Running' },
  { id: 'queued', label: 'Waiting' },
  { id: 'done', label: 'Done' },
  { id: 'failed', label: 'Failed' },
  { id: 'stopped', label: 'Stopped' },
];

// ============================
// Helpers
// ============================

export function isActive(status: JobStatus): boolean {
  return ACTIVE_STATUSES.has(status);
}

export function matchesChip(job: JobSummary, chip: StatusChip): boolean {
  if (chip === 'all') return true;
  if (chip === 'stopped') return STOPPED_STATUSES.has(job.status);
  return job.status === chip;
}

export function matchesQuery(job: JobSummary, q: string): boolean {
  const needle = q.trim().toLowerCase();
  if (needle === '') return true;
  return [String(job.id), job.name, job.owner].some((field) => field.toLowerCase().includes(needle));
}

// ============================
// Main logic
// ============================

export function filterJobs(jobs: JobSummary[], filter: JobFilter): JobSummary[] {
  return jobs.filter((job) => matchesChip(job, filter.chip) && matchesQuery(job, filter.q));
}

export function newestFirst(jobs: JobSummary[]): JobSummary[] {
  return [...jobs].sort((a, b) => b.id - a.id);
}

export function activeIds(jobs: JobSummary[]): number[] {
  return jobs.filter((job) => isActive(job.status)).map((job) => job.id);
}

export function toggleId(selected: ReadonlySet<number>, id: number, on: boolean): Set<number> {
  const next = new Set(selected);
  if (on) next.add(id);
  else next.delete(id);
  return next;
}

export function jobColumns(includeOwner: boolean): Column<JobSummary>[] {
  const base: Column<JobSummary>[] = [
    { key: 'select', label: '' },
    { key: 'id', label: 'No.', sortable: true, value: (job) => job.id },
    { key: 'name', label: 'Name', sortable: true, value: (job) => job.name },
    { key: 'status', label: 'Status', sortable: true, value: (job) => job.status },
    { key: 'vram', label: 'VRAM GB', sortable: true, align: 'right', value: (job) => job.vram },
  ];
  const owner: Column<JobSummary>[] = includeOwner
    ? [{ key: 'owner', label: 'Owner', sortable: true, value: (job) => job.owner }]
    : [];
  const tail: Column<JobSummary>[] = [
    { key: 'started', label: 'Started / Duration', sortable: true, value: (job) => job.started_at ?? 0 },
    { key: 'exit', label: 'Exit', sortable: true, align: 'right', value: (job) => job.exit_code ?? '' },
    { key: 'actions', label: '' },
  ];
  return [...base, ...owner, ...tail];
}

export function jobsQueryPath(everyone: boolean): string {
  return everyone ? '/jobs?all=1' : '/jobs';
}
