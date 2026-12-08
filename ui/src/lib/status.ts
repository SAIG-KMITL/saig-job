import type { JobStatus } from './types';

export type StatusTone = 'queued' | 'info' | 'ok' | 'danger' | 'idle' | 'warn';

const STATUS_TONE: Record<JobStatus, StatusTone> = {
  queued: 'queued',
  running: 'info',
  done: 'ok',
  failed: 'danger',
  cancelled: 'idle',
  killed: 'danger',
  timeout: 'warn',
};

export function statusTone(status: JobStatus): StatusTone {
  return STATUS_TONE[status];
}

export function isPulsing(status: JobStatus): boolean {
  return status === 'running';
}
