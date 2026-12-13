import { describe, expect, it } from 'vitest';
import { EMPTY_SELECTION, moveIndex, rangeBetween, selectAll, selectClick, selectedInOrder } from '../../../src/pages/files/selection';

const ORDER = ['/a', '/b', '/c', '/d'];
const PLAIN = { ctrl: false, shift: false };
const CTRL = { ctrl: true, shift: false };
const SHIFT = { ctrl: false, shift: true };

describe('selection', () => {
  it('plain click selects one row and sets the anchor', () => {
    const next = selectClick(ORDER, EMPTY_SELECTION, '/b', PLAIN);
    expect([...next.selected]).toEqual(['/b']);
    expect(next.anchor).toBe('/b');
  });

  it('ctrl click toggles rows', () => {
    const one = selectClick(ORDER, EMPTY_SELECTION, '/a', PLAIN);
    const two = selectClick(ORDER, one, '/c', CTRL);
    expect(selectedInOrder(ORDER, two)).toEqual(['/a', '/c']);
    const back = selectClick(ORDER, two, '/a', CTRL);
    expect(selectedInOrder(ORDER, back)).toEqual(['/c']);
  });

  it('shift click selects the range from the anchor', () => {
    const anchored = selectClick(ORDER, EMPTY_SELECTION, '/b', PLAIN);
    const range = selectClick(ORDER, anchored, '/d', SHIFT);
    expect(selectedInOrder(ORDER, range)).toEqual(['/b', '/c', '/d']);
    expect(range.anchor).toBe('/b');
  });

  it('ctrl+a selects everything and move index clamps to the list', () => {
    expect(selectedInOrder(ORDER, selectAll(ORDER))).toEqual(ORDER);
    expect(rangeBetween(ORDER, '/d', '/a')).toEqual(ORDER);
    expect(moveIndex(0, -1, 4)).toBe(0);
    expect(moveIndex(3, 1, 4)).toBe(3);
    expect(moveIndex(0, 0, 0)).toBe(-1);
  });
});
