import { describe, expect, it } from 'vitest';
import { fuzzyFilter, fuzzyScore } from '../../src/lib/fuzzy';
import { buildItems } from '../../src/lib/palette';

const NOOP = { toggleTheme: () => {}, logout: async () => {} };
const JOB = {
  id: 12,
  owner: 'alice',
  name: 'train',
  status: 'running' as const,
  vram: 4,
  exit_code: null,
  started_at: null,
  finished_at: null,
};

describe('fuzzyScore', () => {
  it('returns null when letters are missing', () => {
    expect(fuzzyScore('xyz', 'New job')).toBeNull();
  });

  it('matches letters in order with any gaps', () => {
    expect(fuzzyScore('nj', 'New job')).not.toBeNull();
    expect(fuzzyScore('jn', 'New job')).toBeNull();
  });

  it('ranks a substring hit above a scattered match', () => {
    expect(fuzzyScore('job', 'Jobs')).toBeGreaterThan(fuzzyScore('job', 'Just open browser') ?? 0);
  });

  it('treats an empty query as a match for everything', () => {
    expect(fuzzyScore('  ', 'anything')).toBe(0);
  });
});

describe('fuzzyFilter and palette items', () => {
  it('filters and orders items by score', () => {
    const items = ['Terminal', 'Files', 'Guide'];
    expect(fuzzyFilter('fi', items, (s) => s)).toEqual(['Files']);
  });

  it('adds the admin page and recent jobs only when allowed', () => {
    const labels = (isAdmin: boolean): string[] => buildItems([JOB], isAdmin, NOOP).map((item) => item.label);
    expect(labels(false)).toContain('Jobs');
    expect(labels(false)).toContain('Job #12 train');
    expect(labels(false)).not.toContain('Admin');
    expect(labels(true)).toContain('Admin');
  });

  it('finds a recent job by its name', () => {
    const items = buildItems([JOB], false, NOOP);
    expect(fuzzyFilter('train', items, (item) => item.label)[0].label).toBe('Job #12 train');
  });
});
