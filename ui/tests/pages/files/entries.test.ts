import { describe, expect, it } from 'vitest';
import type { FileEntry } from '$lib/filesApi';
import {
  filterEntries,
  formatMode,
  formatOctal,
  formatRelative,
  formatSize,
  showEdgeSpaces,
  sortEntries,
  visibleEntries,
} from '../../../src/pages/files/entries';

function entry(name: string, type: FileEntry['type'] = 'file', size = 0): FileEntry {
  return { name, type, size, mtime: 1000, mode: 0o644 };
}

describe('mode', () => {
  it('shows symbolic bits with a d or l prefix for dirs and links', () => {
    expect(formatMode(493, 'file')).toBe('rwxr-xr-x');
    expect(formatMode(420, 'file')).toBe('rw-r--r--');
    expect(formatMode(493, 'dir')).toBe('drwxr-xr-x');
    expect(formatMode(511, 'link')).toBe('lrwxrwxrwx');
  });

  it('shows octal for the tooltip', () => {
    expect(formatOctal(493)).toBe('755');
    expect(formatOctal(420)).toBe('644');
  });
});

describe('edge spaces', () => {
  it('shows spaces at the ends as a visible mark', () => {
    expect(showEdgeSpaces('Downloads ')).toBe('Downloads␣');
    expect(showEdgeSpaces(' a  b ')).toBe('␣a  b␣');
  });

  it('leaves names without edge spaces unchanged', () => {
    expect(showEdgeSpaces('Downloads')).toBe('Downloads');
  });
});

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
