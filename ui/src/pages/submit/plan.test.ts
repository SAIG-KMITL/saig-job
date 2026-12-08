import { describe, expect, it } from 'vitest';
import { planRows, queuedAhead } from './plan';

describe('planRows', () => {
  it('shows server defaults for unset limits', () => {
    const rows = planRows({ command: 'python a.py', vram: 4, mounts: ['d:/data'] });
    expect(rows.find((row) => row.label === 'CPUs')?.value).toBe('server default');
    expect(rows.find((row) => row.label === 'VRAM')?.value).toBe('4 GB');
    expect(rows.find((row) => row.label === 'Mounts')?.value).toBe('1');
  });
});

describe('queuedAhead', () => {
  it('counts only queued jobs', () => {
    const jobs = [
      { id: 1, status: 'queued' },
      { id: 2, status: 'running' },
      { id: 3, status: 'queued' },
    ] as Parameters<typeof queuedAhead>[0];
    expect(queuedAhead(jobs)).toBe(2);
  });
});
