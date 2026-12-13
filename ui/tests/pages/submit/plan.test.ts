import { describe, expect, it } from 'vitest';
import { planSummary } from '../../../src/pages/submit/plan';

describe('planSummary', () => {
  it('says the job starts now when nothing is queued', () => {
    expect(planSummary('ok', 0)).toBe('Starts now');
  });

  it('counts the jobs ahead', () => {
    expect(planSummary('ok', 1)).toBe('Waits: 1 job ahead');
    expect(planSummary('ok', 2)).toBe('Waits: 2 jobs ahead');
  });

  it('shows nothing until a check has finished', () => {
    expect(planSummary('idle', null)).toBe('');
    expect(planSummary('error', 0)).toBe('');
    expect(planSummary('checking', 0)).toBe('Checking...');
  });
});
