import { describe, expect, it } from 'vitest';
import { emptyLogText, statusTone } from '../../src/lib/status';
import type { JobStatus } from '../../src/lib/types';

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

describe('emptyLogText', () => {
  it('says the job is waiting while it is not finished', () => {
    expect(emptyLogText('running')).toBe('Waiting for output…');
    expect(emptyLogText('queued')).toBe('Waiting for output…');
  });

  it('says nothing was printed once the job ended', () => {
    expect(emptyLogText('done')).toBe('This job printed nothing.');
  });
});
