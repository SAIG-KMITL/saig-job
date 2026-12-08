import type { JobSummary } from '$lib/types';
import type { JobSpec } from './spec';

// ============================
// Types
// ============================

export interface PlanRow {
  label: string;
  value: string;
}

// ============================
// Main logic
// ============================

const SERVER_DEFAULT = 'server default';

export function planRows(spec: JobSpec): PlanRow[] {
  return [
    { label: 'Name', value: spec.name ?? '(folder name)' },
    { label: 'Runs', value: spec.notebook ?? spec.command ?? '' },
    { label: 'VRAM', value: spec.vram === undefined ? '' : `${spec.vram} GB` },
    { label: 'CPUs', value: spec.cpus === undefined ? SERVER_DEFAULT : String(spec.cpus) },
    { label: 'Memory', value: spec.mem === undefined ? SERVER_DEFAULT : `${spec.mem} GB` },
    { label: 'Timeout', value: spec.timeout ?? SERVER_DEFAULT },
    { label: 'Mounts', value: String(spec.mounts?.length ?? 0) },
  ];
}

export function queuedAhead(jobs: JobSummary[]): number {
  return jobs.filter((job) => job.status === 'queued').length;
}
