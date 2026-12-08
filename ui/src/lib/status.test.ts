import { describe, expect, it } from 'vitest';
import { statusTone } from './status';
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
});
