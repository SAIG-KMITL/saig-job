import { describe, expect, it } from 'vitest';
import type { JobStatus, JobSummary } from '$lib/types';
import { activeIds, filterJobs, jobsQueryPath, newestFirst, toggleId } from '../../../src/pages/jobs/jobList';

function job(id: number, status: JobStatus, name = `run-${id}`, owner = 'alice'): JobSummary {
  return { id, owner, name, status, vram: 1, exit_code: null, started_at: null, finished_at: null };
}

const JOBS = [
  job(1, 'done', 'train'),
  job(2, 'running', 'eval'),
  job(3, 'killed', 'sweep', 'bob'),
  job(4, 'queued', 'prep'),
];

describe('filterJobs', () => {
  it('filters by status chip, with Stopped covering cancelled, killed and timeout', () => {
    expect(filterJobs(JOBS, { q: '', chip: 'stopped' }).map((j) => j.id)).toEqual([3]);
    expect(filterJobs(JOBS, { q: '', chip: 'running' }).map((j) => j.id)).toEqual([2]);
    expect(filterJobs(JOBS, { q: '', chip: 'all' })).toHaveLength(4);
  });

  it('matches the search text against id, name and owner', () => {
    expect(filterJobs(JOBS, { q: 'EVAL', chip: 'all' }).map((j) => j.id)).toEqual([2]);
    expect(filterJobs(JOBS, { q: 'bob', chip: 'all' }).map((j) => j.id)).toEqual([3]);
    expect(filterJobs(JOBS, { q: ' 4 ', chip: 'all' }).map((j) => j.id)).toEqual([4]);
  });
});

describe('selection and ordering', () => {
  it('lists only active jobs as cancellable', () => {
    expect(activeIds(JOBS)).toEqual([2, 4]);
  });

  it('adds and removes ids without mutating the input set', () => {
    const base = new Set([1]);
    const added = toggleId(base, 2, true);
    expect([...added]).toEqual([1, 2]);
    expect([...toggleId(added, 1, false)]).toEqual([2]);
    expect([...base]).toEqual([1]);
  });

  it('sorts newest first by id', () => {
    expect(newestFirst(JOBS).map((j) => j.id)).toEqual([4, 3, 2, 1]);
  });
});

describe('jobsQueryPath', () => {
  it('asks for all users only when Everyone is on', () => {
    expect(jobsQueryPath(false)).toBe('/jobs');
    expect(jobsQueryPath(true)).toBe('/jobs?all=1');
  });
});
