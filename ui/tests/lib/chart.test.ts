import { describe, expect, it } from 'vitest';
import { CHART_PAD, areaPath, linePath, nearestPoint, scaleX, scaleY, ticksEvery, timeAt, yTicks } from '../../src/lib/chart';

const FRAME = { width: 500 };
const RANGE = { min: 0, max: 100 };
const innerW = 500 - CHART_PAD.left - CHART_PAD.right;

describe('chart geometry', () => {
  it('maps time to x inside the padded plot', () => {
    expect(scaleX(0, RANGE, FRAME)).toBe(CHART_PAD.left);
    expect(scaleX(100, RANGE, FRAME)).toBe(CHART_PAD.left + innerW);
    expect(timeAt(CHART_PAD.left + innerW / 2, RANGE, FRAME)).toBeCloseTo(50);
  });

  it('maps value to y with max at the top', () => {
    expect(scaleY(10, 10)).toBe(CHART_PAD.top);
    expect(scaleY(0, 10)).toBe(CHART_PAD.top + 240 - CHART_PAD.top - CHART_PAD.bottom);
    expect(scaleY(50, 10)).toBe(CHART_PAD.top);
  });

  it('builds line and area paths', () => {
    const points = [
      { t: 0, value: 5 },
      { t: 100, value: 10 },
    ];
    expect(linePath(points, RANGE, 10, FRAME)).toMatch(/^M[\d.]+,[\d.]+ L[\d.]+,[\d.]+$/);
    expect(areaPath(points, RANGE, 10, FRAME)).toMatch(/ Z$/);
    expect(areaPath([], RANGE, 10, FRAME)).toBe('');
  });
});

describe('chart ticks and lookup', () => {
  it('lists ticks on multiples of the step inside the range', () => {
    expect(ticksEvery({ min: 1500, max: 4000 }, 600)).toEqual([1800, 2400, 3000, 3600]);
  });

  it('lists evenly spaced y ticks from zero to max', () => {
    expect(yTicks(8, 4)).toEqual([0, 2, 4, 6, 8]);
  });

  it('finds the nearest point by time', () => {
    const points = [
      { t: 10, value: 1 },
      { t: 20, value: 2 },
    ];
    expect(nearestPoint(points, 17)).toEqual({ t: 20, value: 2 });
    expect(nearestPoint([], 17)).toBeNull();
  });
});
