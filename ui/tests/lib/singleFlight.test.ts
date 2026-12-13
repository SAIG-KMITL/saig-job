import { describe, expect, it, vi } from 'vitest';
import { singleFlight } from '../../src/lib/singleFlight';

describe('singleFlight', () => {
  it('runs one task for two quick calls', async () => {
    const gates: Array<() => void> = [];
    const task = vi.fn((_key: string) => new Promise<void>((resolve) => gates.push(() => resolve())));
    const run = singleFlight(task);
    const first = run('a');
    const second = run('a');
    gates.forEach((release) => release());
    await Promise.all([first, second]);
    expect(task).toHaveBeenCalledTimes(1);
  });

  it('runs again after the task finishes', async () => {
    const task = vi.fn(async () => {});
    const run = singleFlight(task);
    await run();
    await run();
    expect(task).toHaveBeenCalledTimes(2);
  });

  it('frees the guard when the task throws', async () => {
    const task = vi.fn(async () => {
      throw new Error('nope');
    });
    const run = singleFlight(task);
    await expect(run()).rejects.toThrow('nope');
    await expect(run()).rejects.toThrow('nope');
    expect(task).toHaveBeenCalledTimes(2);
  });
});
