import { describe, expect, it } from 'vitest';
import { formatClock, formatDuration, formatGb, jobDurationS } from '../../src/lib/format';
import type { JobSummary } from '../../src/lib/types';

const JOB: JobSummary = {
  id: 1,
  owner: 'alice',
  name: 'train',
  status: 'running',
  vram: 4,
  exit_code: null,
  started_at: 1000,
  finished_at: null,
};

describe('format', () => {
  it('formats gigabytes with one decimal', () => {
    expect(formatGb(6.14)).toBe('6.1 GB');
  });

  it('formats local clock time as HH:MM', () => {
    const unix = new Date(2026, 0, 1, 14, 32).getTime() / 1000;
    expect(formatClock(unix)).toBe('14:32');
  });

  it('formats durations in seconds, minutes and hours', () => {
    expect(formatDuration(null)).toBe('–');
    expect(formatDuration(42)).toBe('42s');
    expect(formatDuration(125)).toBe('2m 05s');
    expect(formatDuration(3720)).toBe('1h 02m');
  });

  it('uses now for running jobs and finish time for ended jobs', () => {
    expect(jobDurationS(JOB, 1060)).toBe(60);
    expect(jobDurationS({ ...JOB, finished_at: 1030 }, 1060)).toBe(30);
    expect(jobDurationS({ ...JOB, started_at: null }, 1060)).toBeNull();
  });
});
