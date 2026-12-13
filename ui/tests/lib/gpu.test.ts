import { describe, expect, it } from 'vitest';
import { gpuUsage } from '../../src/lib/gpu';
import type { GpuReply } from '../../src/lib/types';

const REPLY: GpuReply = { card_gb: 24, reserve_gb: 2, jobs_gb: 10, free_gb: 5, running: 1, queued: 0 };

describe('gpuUsage', () => {
  it('uses the jobs memory as used and the card minus reserve as total', () => {
    expect(gpuUsage(REPLY)).toEqual({ used: 10, total: 22 });
  });

  it('never returns a negative total', () => {
    expect(gpuUsage({ ...REPLY, card_gb: 1, reserve_gb: 3 }).total).toBe(0);
  });
});
