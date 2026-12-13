import { describe, expect, it } from 'vitest';
import { isActive, userRows } from '../../../src/pages/admin/admin';
import type { JobSummary } from '$lib/types';

function job(id: number, owner: string, status: JobSummary['status'], vram: number): JobSummary {
  return { id, owner, name: `j${id}`, status, vram, exit_code: null, started_at: null, finished_at: null };
}

describe('admin helpers', () => {
  it('treats queued and running jobs as active', () => {
    expect(isActive(job(1, 'a', 'queued', 1))).toBe(true);
    expect(isActive(job(2, 'a', 'running', 1))).toBe(true);
    expect(isActive(job(3, 'a', 'done', 1))).toBe(false);
  });

  it('groups jobs per user with running, queued and running VRAM', () => {
    const rows = userRows([
      job(1, 'bob', 'running', 4),
      job(2, 'alice', 'queued', 2),
      job(3, 'bob', 'queued', 8),
      job(4, 'bob', 'running', 2),
      job(5, 'alice', 'done', 6),
    ]);
    expect(rows).toEqual([
      { owner: 'alice', running: 0, queued: 1, vram: 0 },
      { owner: 'bob', running: 2, queued: 1, vram: 6 },
    ]);
  });
});
