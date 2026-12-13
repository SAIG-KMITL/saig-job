import { describe, expect, it } from 'vitest';
import { endLine, logFileName, specOf, type JobRow } from '../../../src/pages/jobs/detail';

const JOB: JobRow = {
  id: 12,
  owner: 'alice',
  name: 'train',
  status: 'done',
  vram: 4,
  exit_code: 0,
  started_at: 100,
  finished_at: 200,
  submitted_at: 90,
  container_id: 'c1',
  error: null,
  cpus: 2,
  mem_gb: 8,
  timeout_s: 3600,
  workdir: '/home/alice/proj',
  command: 'python train.py',
  mounts: [],
  env: { SEED: '1' },
};

describe('specOf', () => {
  it('keeps only the submitted spec fields', () => {
    const spec = specOf(JOB);
    expect(Object.keys(spec).sort()).toEqual([
      'command',
      'cpus',
      'env',
      'mem_gb',
      'mounts',
      'name',
      'timeout_s',
      'vram',
      'workdir',
    ]);
  });
});

describe('labels', () => {
  it('builds a log file name and an end line', () => {
    expect(logFileName(JOB)).toBe('job-12-train');
    expect(endLine('done', 0)).toBe('Job done (exit 0)');
    expect(endLine('cancelled', null)).toBe('Job cancelled');
    expect(endLine('failed', 1)).toBe('Job failed (exit 1)');
    expect(endLine('timeout', 124)).toBe('Job timeout (exit 124)');
  });
});
