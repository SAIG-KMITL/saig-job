import { describe, expect, it } from 'vitest';
import { joinPath, matchesExt, parentPath, relativePath, visibleEntries } from '../../src/lib/paths';

describe('paths', () => {
  it('goes up one folder and stops at root', () => {
    expect(parentPath('/srv/u/proj')).toBe('/srv/u');
    expect(parentPath('/srv/u/proj/')).toBe('/srv/u');
    expect(parentPath('/home')).toBe('/');
    expect(parentPath('/')).toBe('/');
  });

  it('joins without doubling the slash', () => {
    expect(joinPath('/', 'a')).toBe('/a');
    expect(joinPath('/srv/u', 'a.py')).toBe('/srv/u/a.py');
  });

  it('matches extensions without case', () => {
    expect(matchesExt('Train.IPYNB', ['.ipynb'])).toBe(true);
    expect(matchesExt('a.py', ['.ipynb'])).toBe(false);
    expect(matchesExt('anything', undefined)).toBe(true);
  });

  it('lists folders first and hides files outside the filter', () => {
    const entry = (
      name: string,
      type: 'file' | 'dir',
    ): { name: string; type: 'file' | 'dir'; size: number; mtime: number; mode: string } => ({
      name,
      type,
      size: 0,
      mtime: 0,
      mode: 'rw-r--r--',
    });
    const names = visibleEntries(
      [entry('b.ipynb', 'file'), entry('z', 'dir'), entry('a.py', 'file'), entry('a', 'dir')],
      ['.ipynb'],
    ).map((item) => item.name);
    expect(names).toEqual(['a', 'z', 'b.ipynb']);
  });
});

describe('relativePath', () => {
  it('makes a path relative to the folder it is inside', () => {
    expect(relativePath('/srv/u/proj', '/srv/u/proj/nb/train.ipynb')).toBe('nb/train.ipynb');
    expect(relativePath('/srv/u/proj/', '/srv/u/proj/a.ipynb')).toBe('a.ipynb');
    expect(relativePath('/srv/u/proj', '/srv/u/other/a.ipynb')).toBe('/srv/u/other/a.ipynb');
  });
});
