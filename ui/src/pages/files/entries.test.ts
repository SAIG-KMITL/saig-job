import { describe, expect, it } from 'vitest';
import type { FileEntry } from '$lib/filesApi';
import { filterEntries, formatRelative, formatSize, sortEntries, visibleEntries } from './entries';

function entry(name: string, type: FileEntry['type'] = 'file', size = 0): FileEntry {
  return { name, type, size, mtime: 1000, mode: 'rw-r--r--' };
}

describe('formatting', () => {
  it('formats sizes with units', () => {
    expect(formatSize(512)).toBe('512 B');
    expect(formatSize(1536)).toBe('1.5 KB');
    expect(formatSize(3 * 1024 ** 3)).toBe('3.0 GB');
  });

  it('formats relative times in coarse steps', () => {
    const now = 10_000_000 * 1000;
    expect(formatRelative(10_000_000 - 30, now)).toBe('just now');
    expect(formatRelative(10_000_000 - 300, now)).toBe('5 min ago');
    expect(formatRelative(10_000_000 - 7200, now)).toBe('2 h ago');
    expect(formatRelative(10_000_000 - 2 * 86400, now)).toBe('2 d ago');
  });
});

describe('sorting and filtering', () => {
  it('puts folders first then names in natural order', () => {
    const sorted = sortEntries([entry('b10'), entry('src', 'dir'), entry('b2'), entry('docs', 'dir')]);
    expect(sorted.map((item) => item.name)).toEqual(['docs', 'src', 'b2', 'b10']);
  });

  it('hides dotfiles unless asked and matches the query case-insensitively', () => {
    const entries = [entry('.env'), entry('Notes.md'), entry('run.py')];
    expect(filterEntries(entries, { query: '', showHidden: false }).map((item) => item.name)).toEqual([
      'Notes.md',
      'run.py',
    ]);
    expect(filterEntries(entries, { query: 'NOTE', showHidden: true }).map((item) => item.name)).toEqual(['Notes.md']);
    expect(visibleEntries(entries, { query: 'env', showHidden: true })).toHaveLength(1);
  });
});
