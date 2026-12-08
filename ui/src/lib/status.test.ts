import { describe, expect, it } from 'vitest';
import { isPulsing, statusTone } from './status';
import type { JobStatus } from './types';

describe('statusTone', () => {
  it.each<[JobStatus, string]>([
    ['queued', 'queued'],
    ['running', 'info'],
    ['done', 'ok'],
    ['failed', 'danger'],
    ['cancelled', 'idle'],
    ['killed', 'danger'],
    ['timeout', 'warn'],
  ])('maps %s to %s', (status, tone) => {
    expect(statusTone(status)).toBe(tone);
  });

  it('pulses only while running', () => {
    expect(isPulsing('running')).toBe(true);
    expect(isPulsing('queued')).toBe(false);
  });
});
