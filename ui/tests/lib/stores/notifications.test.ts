import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { setSession } from '../../../src/lib/stores/session.svelte';
import { finishKind, isTerminal, JOB_POLL_MS, newlyFinished, notifications, watchJobs } from '../../../src/lib/stores/notifications.svelte';
import { toasts } from '../../../src/lib/stores/toasts.svelte';
import type { JobSummary, JobStatus } from '../../../src/lib/types';

const ME = {
  user: { name: 'alice', uid: 1000, home: '/home/alice', is_admin: false },
  csrf: 'tok',
  config: { jobs_root: '/jobs', upload_chunk_bytes: 1024, home: '/home/alice' },
};

function job(id: number, status: JobStatus): JobSummary {
  return {
    id,
    owner: 'alice',
    name: `run${id}`,
    status,
    vram: 1,
    exit_code: null,
    started_at: null,
    finished_at: null,
  };
}

function jsonResponse(jobs: JobSummary[]): Response {
  return new Response(JSON.stringify({ jobs }), { status: 200, headers: { 'Content-Type': 'application/json' } });
}

describe('job status helpers', () => {
  it('treats only final statuses as terminal', () => {
    expect(isTerminal('running')).toBe(false);
    expect(isTerminal('queued')).toBe(false);
    expect(isTerminal('timeout')).toBe(true);
  });

  it('maps finished status to a toast kind', () => {
    expect(finishKind('done')).toBe('ok');
    expect(finishKind('killed')).toBe('danger');
    expect(finishKind('cancelled')).toBe('info');
  });

  it('reports only jobs that moved from active to terminal', () => {
    const previous = new Map<number, JobStatus>([
      [1, 'running'],
      [2, 'done'],
      [3, 'queued'],
    ]);
    const moved = newlyFinished(previous, [job(1, 'done'), job(2, 'done'), job(3, 'running'), job(4, 'failed')]);
    expect(moved.map((item) => item.id)).toEqual([1]);
  });
});

describe('watchJobs', () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    vi.useFakeTimers();
    setSession(ME);
    notifications.unread = 0;
    toasts.items = [];
    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it('polls own jobs only, every 10 s, and toasts when a job finishes', async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([job(7, 'running')]))
      .mockResolvedValueOnce(jsonResponse([job(7, 'done')]));

    const stop = watchJobs();
    await vi.advanceTimersByTimeAsync(0);
    expect(String(fetchMock.mock.calls[0][0])).toBe('/api/jobs');

    await vi.advanceTimersByTimeAsync(JOB_POLL_MS);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(String(fetchMock.mock.calls[1][0])).toBe('/api/jobs');
    expect(toasts.items.map((item) => item.text)).toEqual(['Job #7 run7 done']);
    expect(notifications.unread).toBe(1);
    stop();
  });

  it('does not notify for jobs already finished at the first poll', async () => {
    fetchMock.mockResolvedValue(jsonResponse([job(3, 'failed')]));
    const stop = watchJobs();
    await vi.advanceTimersByTimeAsync(JOB_POLL_MS);
    expect(toasts.items).toEqual([]);
    stop();
  });
});
