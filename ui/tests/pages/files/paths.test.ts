import { describe, expect, it } from 'vitest';
import {
  baseName,
  crumbsFor,
  extName,
  filesHref,
  isInside,
  joinPath,
  parentPath,
  pathFromParam,
  shellQuote,
  uniqueName,
} from '../../../src/pages/files/paths';

describe('path helpers', () => {
  it('joins and splits paths', () => {
    expect(joinPath('/', 'etc')).toBe('/etc');
    expect(joinPath('/home/a', 'x.py')).toBe('/home/a/x.py');
    expect(parentPath('/home/a/x')).toBe('/home/a');
    expect(parentPath('/home')).toBe('/');
    expect(baseName('/home/a/x.py')).toBe('x.py');
  });

  it('reads extensions in lower case, ignoring dotfiles', () => {
    expect(extName('Report.PDF')).toBe('.pdf');
    expect(extName('.bashrc')).toBe('');
    expect(extName('noext')).toBe('');
  });

  it('builds breadcrumbs and route hrefs', () => {
    expect(crumbsFor('/home/a')).toEqual([
      { label: 'home', path: '/home' },
      { label: 'a', path: '/home/a' },
    ]);
    expect(filesHref('/home/a b?/c')).toBe('/files/home/a%20b%3F/c');
    expect(pathFromParam('home/a', '/home/z')).toBe('/home/a');
    expect(pathFromParam(undefined, '/home/z')).toBe('/home/z');
  });

  it('makes conflict names with a number before the extension', () => {
    expect(uniqueName('a.txt', new Set())).toBe('a.txt');
    expect(uniqueName('a.txt', new Set(['a.txt']))).toBe('a (1).txt');
    expect(uniqueName('a.txt', new Set(['a.txt', 'a (1).txt']))).toBe('a (2).txt');
    expect(uniqueName('dir', new Set(['dir']))).toBe('dir (1)');
  });

  it('quotes shell arguments only when needed', () => {
    expect(shellQuote('/home/a/x.py')).toBe('/home/a/x.py');
    expect(shellQuote('/home/a/my file.py')).toBe("'/home/a/my file.py'");
    expect(shellQuote("it's")).toBe("'it'\\''s'");
  });

  it('checks whether a path is inside a folder', () => {
    expect(isInside('/home/a/x', '/home/a')).toBe(true);
    expect(isInside('/home/ab', '/home/a')).toBe(false);
    expect(isInside('/home/a', '/home/a')).toBe(true);
  });
});
