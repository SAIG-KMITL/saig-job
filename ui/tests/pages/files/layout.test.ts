import { describe, expect, it } from 'vitest';
import { PLACES_BREAKPOINT, fitsFilter, hiddenColumnsFor, isCompactLayout } from '../../../src/pages/files/layout';

describe('isCompactLayout', () => {
  it('collapses the places pane below the breakpoint only', () => {
    expect(isCompactLayout(PLACES_BREAKPOINT - 1)).toBe(true);
    expect(isCompactLayout(PLACES_BREAKPOINT)).toBe(false);
  });
});

describe('hiddenColumnsFor', () => {
  it('shows every optional column on wide layouts', () => {
    expect(hiddenColumnsFor(1280)).toEqual([]);
    expect(hiddenColumnsFor(900)).toEqual([]);
  });

  it('hides perms below 900px', () => {
    expect(hiddenColumnsFor(899)).toEqual(['mode']);
    expect(hiddenColumnsFor(700)).toEqual(['mode']);
  });

  it('also hides modified below 700px', () => {
    expect(hiddenColumnsFor(699)).toEqual(['mode', 'modified']);
    expect(hiddenColumnsFor(360)).toEqual(['mode', 'modified']);
  });
});

describe('fitsFilter', () => {
  it('fits when the free space covers the filter width', () => {
    expect(fitsFilter(600, 380)).toBe(true);
  });

  it('does not fit one pixel short', () => {
    expect(fitsFilter(600, 381)).toBe(false);
  });
});
