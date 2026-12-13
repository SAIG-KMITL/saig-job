import { describe, expect, it } from 'vitest';
import { matchesExt } from '../../../src/lib/paths';
import { folderText, resolvePath, wrongExtText } from '../../../src/lib/components/pathPicker';

// ============================
// Config
// ============================
const HOME = '/home/alice';
const CWD = '/home/alice/projects';

// ============================
// Main logic
// ============================
describe('resolvePath', () => {
  it('returns absolute paths unchanged', () => {
    expect(resolvePath('/srv/data', CWD, HOME)).toBe('/srv/data');
  });

  it('expands ~ to home', () => {
    expect(resolvePath('~', CWD, HOME)).toBe(HOME);
    expect(resolvePath('~/runs/a.ipynb', CWD, HOME)).toBe('/home/alice/runs/a.ipynb');
  });

  it('joins relative paths to the current folder', () => {
    expect(resolvePath('notebooks/x.ipynb', CWD, HOME)).toBe('/home/alice/projects/notebooks/x.ipynb');
    expect(resolvePath('./x', CWD, HOME)).toBe('/home/alice/projects/x');
  });

  it('resolves .. segments and stops at root', () => {
    expect(resolvePath('..', CWD, HOME)).toBe('/home/alice');
    expect(resolvePath('../../other', CWD, HOME)).toBe('/home/other');
    expect(resolvePath('/../../..', CWD, HOME)).toBe('/');
  });

  it('drops trailing and repeated slashes', () => {
    expect(resolvePath('/srv/data/', CWD, HOME)).toBe('/srv/data');
    expect(resolvePath('/srv//data///', CWD, HOME)).toBe('/srv/data');
    expect(resolvePath('sub/', CWD, HOME)).toBe('/home/alice/projects/sub');
  });

  it('trims spaces and keeps root as root', () => {
    expect(resolvePath('  /srv  ', CWD, HOME)).toBe('/srv');
    expect(resolvePath('/', CWD, HOME)).toBe('/');
  });
});

describe('matchesExt', () => {
  it('accepts any case of the extension', () => {
    expect(matchesExt('/a/Run.IPYNB', ['.ipynb'])).toBe(true);
    expect(matchesExt('/a/run.ipynb', ['.IPYNB'])).toBe(true);
  });

  it('rejects other extensions and extensions in folder names', () => {
    expect(matchesExt('/a/run.py', ['.ipynb'])).toBe(false);
    expect(matchesExt('/a/x.ipynb/inner', ['.ipynb'])).toBe(false);
  });

  it('accepts everything when no extension is set', () => {
    expect(matchesExt('/a/run.py', undefined)).toBe(true);
    expect(matchesExt('/a/run.py', [])).toBe(true);
  });
});

describe('folderText', () => {
  it('adds a trailing slash except at root', () => {
    expect(folderText('/home/alice')).toBe('/home/alice/');
    expect(folderText('/')).toBe('/');
  });
});

describe('wrongExtText', () => {
  it('names the allowed extensions', () => {
    expect(wrongExtText(['.ipynb'])).toBe('Choose a .ipynb file.');
    expect(wrongExtText(['.yaml', '.yml'])).toBe('Choose a .yaml or .yml file.');
  });
});
