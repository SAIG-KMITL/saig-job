import { describe, expect, it } from 'vitest';
import { hiddenLabels, trailCrumbs, trailParts } from '../../../src/pages/files/trail';

const crumbs = (...labels: string[]) => labels.map((label) => ({ label, href: `#/${label}` }));

describe('trailParts', () => {
  it('keeps short paths whole', () => {
    const items = crumbs('home', 'a', 'b');
    expect(trailParts(items, 2)).toEqual(items);
  });

  it('keeps first and last two segments with a gap in the middle', () => {
    const items = crumbs('home', 'a', 'b', 'c', 'd');
    expect(trailParts(items, 2)).toEqual([items[0], null, items[3], items[4]]);
  });
});

describe('hiddenLabels', () => {
  it('lists the middle segments that are collapsed', () => {
    expect(hiddenLabels(crumbs('home', 'a', 'b', 'c', 'd'), 2)).toBe('a / b');
  });

  it('is empty when nothing is collapsed', () => {
    expect(hiddenLabels(crumbs('home', 'a'), 2)).toBe('');
  });
});

describe('trailCrumbs', () => {
  it('maps each segment to its folder link', () => {
    expect(trailCrumbs('/home/alice/project')).toEqual([
      { label: 'home', href: '#/files/home' },
      { label: 'alice', href: '#/files/home/alice' },
      { label: 'project', href: '#/files/home/alice/project' },
    ]);
  });

  it('encodes segments that hold spaces', () => {
    expect(trailCrumbs('/a b')).toEqual([{ label: 'a b', href: '#/files/a%20b' }]);
  });

  it('falls back to the root crumb for /', () => {
    expect(trailCrumbs('/')).toEqual([{ label: '/' }]);
  });
});
