import { describe, expect, it } from 'vitest';
import {
  DRAG_MIME,
  decodeDragPaths,
  encodeDragPaths,
  isExternalDrag,
  isInternalDrag,
  pathFromHref,
  retargetRelPath,
} from '../../../src/pages/files/transfer';

describe('drag and drop helpers', () => {
  it('round-trips dragged paths and ignores bad payloads', () => {
    expect(decodeDragPaths(encodeDragPaths(['/a b', '/c']))).toEqual(['/a b', '/c']);
    expect(decodeDragPaths('not json')).toEqual([]);
    expect(decodeDragPaths('{"x":1}')).toEqual([]);
  });

  it('tells internal row drags from desktop file drops', () => {
    expect(isInternalDrag([DRAG_MIME])).toBe(true);
    expect(isExternalDrag(['Files'])).toBe(true);
    expect(isExternalDrag([DRAG_MIME])).toBe(false);
  });

  it('retargets a relative path after a conflict rename', () => {
    const targets = new Map<string, string | null>([
      ['proj', 'proj (1)'],
      ['skip', null],
    ]);
    expect(retargetRelPath('proj/data/x.csv', targets)).toBe('proj (1)/data/x.csv');
    expect(retargetRelPath('skip/x', targets)).toBeNull();
    expect(retargetRelPath('unknown/x', targets)).toBeNull();
  });

  it('reads a folder path out of a breadcrumb link', () => {
    expect(pathFromHref('#/files/home/a%20b/c')).toBe('/home/a b/c');
    expect(pathFromHref('#/files')).toBe('/');
    expect(pathFromHref('#/jobs')).toBeNull();
  });
});
