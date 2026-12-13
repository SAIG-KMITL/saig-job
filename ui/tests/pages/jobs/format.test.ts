import { describe, expect, it } from 'vitest';
import { formatDuration, formatRunDuration, runDurationS } from '../../../src/pages/jobs/format';

describe('formatDuration', () => {
  it('uses the largest two units', () => {
    expect(formatDuration(12)).toBe('12s');
    expect(formatDuration(249)).toBe('4m 09s');
    expect(formatDuration(3720)).toBe('1h 02m');
  });
});

describe('runDurationS', () => {
  it('uses now for a job still running and null before start', () => {
    expect(runDurationS(100, null, 160)).toBe(60);
    expect(runDurationS(100, 130, 999)).toBe(30);
    expect(runDurationS(null, null, 999)).toBeNull();
    expect(formatRunDuration(null, null, 999)).toBe('—');
  });
});
