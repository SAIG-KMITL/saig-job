import { describe, expect, it } from 'vitest';
import { historyRange, HISTORY_WINDOW_S, recentJobs, RECENT_JOB_COUNT, runningVram } from '../../../src/pages/dashboard/dashboard';
import type { JobSummary } from '$lib/types';

function job(id: number, status: JobSummary['status'], vram: number): JobSummary {
  return { id, owner: 'alice', name: `j${id}`, status, vram, exit_code: null, started_at: null, finished_at: null };
}

describe('dashboard helpers', () => {
  it('returns the newest jobs first, capped to the recent count', () => {
    const jobs = Array.from({ length: 12 }, (_, index) => job(index + 1, 'done', 1));
    const recent = recentJobs(jobs);
    expect(recent).toHaveLength(RECENT_JOB_COUNT);
    expect(recent[0].id).toBe(12);
    expect(recent[RECENT_JOB_COUNT - 1].id).toBe(3);
  });

  it('sums VRAM of running jobs only', () => {
    const jobs = [job(1, 'running', 4), job(2, 'queued', 8), job(3, 'running', 2.5), job(4, 'done', 6)];
    expect(runningVram(jobs)).toBe(6.5);
  });

  it('covers the last hour ending now', () => {
    expect(historyRange(10_000)).toEqual({ min: 10_000 - HISTORY_WINDOW_S, max: 10_000 });
  });
});
