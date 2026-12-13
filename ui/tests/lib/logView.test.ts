import { describe, expect, it } from 'vitest';
import { BOTTOM_THRESHOLD_PX, downloadName, isNearBottom } from '../../src/lib/logView';

describe('isNearBottom', () => {
  it('is true when the view sits within the threshold of the end', () => {
    expect(isNearBottom({ scrollTop: 900, clientHeight: 100, scrollHeight: 1000 })).toBe(true);
    expect(isNearBottom({ scrollTop: 900 - BOTTOM_THRESHOLD_PX, clientHeight: 100, scrollHeight: 1000 })).toBe(true);
  });

  it('is false when scrolled up past the threshold', () => {
    expect(isNearBottom({ scrollTop: 0, clientHeight: 100, scrollHeight: 1000 })).toBe(false);
  });
});

describe('downloadName', () => {
  it('builds a safe .txt name from the job name', () => {
    expect(downloadName('job 12/train run')).toBe('job-12-train-run.txt');
  });

  it('falls back when nothing usable is left', () => {
    expect(downloadName('///')).toBe('log.txt');
  });
});
