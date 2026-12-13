import { api } from '$lib/api/api';
import type { JobStatus, JobSummary, ToastKind } from '$lib/api/types';
import { toast } from './toasts.svelte';

export const JOB_POLL_MS = 10000;
export const OWN_JOBS_PATH = '/jobs';
const TERMINAL: ReadonlySet<JobStatus> = new Set(['done', 'failed', 'cancelled', 'killed', 'timeout']);
const ERROR_STATUSES: ReadonlySet<JobStatus> = new Set(['failed', 'killed', 'timeout']);

export const notifications = $state({ unread: 0 });

export function isTerminal(status: JobStatus): boolean {
  return TERMINAL.has(status);
}

export function finishKind(status: JobStatus): ToastKind {
  if (status === 'done') return 'ok';
  if (ERROR_STATUSES.has(status)) return 'danger';
  return 'info';
}

export function jobFinishedText(job: JobSummary): string {
  return `Job #${job.id} ${job.name} ${job.status}`;
}

export function notifyJobFinished(job: JobSummary): void {
  notifications.unread += 1;
  toast(jobFinishedText(job), finishKind(job.status));
  if ('Notification' in window && Notification.permission === 'granted') {
    new Notification(jobFinishedText(job));
  }
}

export async function requestBrowserNotifications(): Promise<NotificationPermission | null> {
  if (!('Notification' in window)) return null;
  return Notification.requestPermission();
}

export function markAllRead(): void {
  notifications.unread = 0;
}

export function newlyFinished(previous: Map<number, JobStatus>, jobs: JobSummary[]): JobSummary[] {
  return jobs.filter((job) => {
    const before = previous.get(job.id);
    return before !== undefined && !isTerminal(before) && isTerminal(job.status);
  });
}

export function watchJobs(intervalMs: number = JOB_POLL_MS): () => void {
  const seen = new Map<number, JobStatus>();
  let seeded = false;

  const poll = async (): Promise<void> => {
    const reply = await api<{ jobs: JobSummary[] }>('GET', OWN_JOBS_PATH).catch(() => null);
    if (!reply) return;
    if (seeded) newlyFinished(seen, reply.jobs).forEach(notifyJobFinished);
    reply.jobs.forEach((job) => seen.set(job.id, job.status));
    seeded = true;
  };

  const timer = setInterval(poll, intervalMs);
  void poll();
  return () => clearInterval(timer);
}
