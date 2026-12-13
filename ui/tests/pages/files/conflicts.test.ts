import { describe, expect, it, vi } from 'vitest';
import { planTargets, resolveConflicts } from '../../../src/pages/files/conflicts';

describe('conflicts', () => {
  it('asks once per clashing name and reuses an apply-to-all answer', async () => {
    const ask = vi.fn(async () => ({ action: 'keep' as const, applyAll: true }));
    const decisions = await resolveConflicts(['a.txt', 'new.txt', 'b.txt'], new Set(['a.txt', 'b.txt']), ask);
    expect(ask).toHaveBeenCalledTimes(1);
    expect(decisions.get('a.txt')).toBe('keep');
    expect(decisions.get('b.txt')).toBe('keep');
    expect(decisions.has('new.txt')).toBe(false);
  });

  it('asks again for each name when apply-to-all is off', async () => {
    const ask = vi.fn(async () => ({ action: 'skip' as const, applyAll: false }));
    await resolveConflicts(['a.txt', 'b.txt'], new Set(['a.txt', 'b.txt']), ask);
    expect(ask).toHaveBeenCalledTimes(2);
  });

  it('plans keep-both names as "name (1)" and skips skipped files', () => {
    const decisions = new Map([
      ['a.txt', 'keep' as const],
      ['b.txt', 'skip' as const],
      ['c.txt', 'replace' as const],
    ]);
    const targets = planTargets(['a.txt', 'b.txt', 'c.txt', 'd.txt'], new Set(['a.txt', 'b.txt', 'c.txt']), decisions);
    expect(targets.get('a.txt')).toBe('a (1).txt');
    expect(targets.get('b.txt')).toBeNull();
    expect(targets.get('c.txt')).toBe('c.txt');
    expect(targets.get('d.txt')).toBe('d.txt');
  });

  it('does not reuse a keep-both name twice in one batch', () => {
    const decisions = new Map([
      ['a.txt', 'keep' as const],
      ['a (1).txt', 'keep' as const],
    ]);
    const targets = planTargets(['a.txt', 'a (1).txt'], new Set(['a.txt', 'a (1).txt']), decisions);
    expect(targets.get('a.txt')).toBe('a (2).txt');
  });
});
