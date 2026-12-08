import { describe, expect, it, vi } from 'vitest';
import { singleFlight } from './singleFlight';

describe('singleFlight', () => {
  it('runs one task for two quick calls', async () => {
    let finish: () => void = () => {};
    const task = vi.fn(() => new Promise<void>((resolve) => (finish = resolve)));
    const run = singleFlight(task);
    const first = run('a');
    const second = run('a');
    finish();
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
