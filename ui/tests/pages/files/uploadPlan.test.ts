import { describe, expect, it, vi } from 'vitest';
import { ApiError } from '$lib/api';
import type { DroppedTree } from '../../../src/pages/files/dropEntries';
import type { ConflictDecision } from '../../../src/pages/files/conflicts';
import { queueDroppedTree } from '../../../src/pages/files/uploadPlan';

function treeOf(): DroppedTree {
  return {
    roots: ['proj', 'a.txt'],
    dirs: ['proj', 'proj/empty'],
    files: [
      { relPath: 'proj/x.py', file: new File(['12'], 'x.py') },
      { relPath: 'a.txt', file: new File(['abc'], 'a.txt') },
    ],
  };
}

describe('queueDroppedTree', () => {
  it('creates folders, renames conflicts and queues every file with its final path', async () => {
    const mkdir = vi.fn<(path: string) => Promise<unknown>>(async () => ({}));
    const enqueue = vi.fn<(sources: Array<{ path: string; size: number }>) => void>();
    const ask = vi.fn<(name: string) => Promise<ConflictDecision>>(async () => ({ action: 'keep', applyAll: true }));
    const count = await queueDroppedTree(treeOf(), '/home/a', new Set(['proj', 'a.txt']), { mkdir, enqueue, ask });

    expect(count).toBe(2);
    expect(mkdir.mock.calls.map((call) => call[0])).toEqual(['/home/a/proj (1)', '/home/a/proj (1)/empty']);
    const sources = enqueue.mock.calls[0][0];
    expect(sources.map((s) => [s.path, s.size])).toEqual([
      ['/home/a/proj (1)/x.py', 2],
      ['/home/a/a (1).txt', 3],
    ]);
  });

  it('skips skipped roots and treats an existing folder as fine', async () => {
    const mkdir = vi.fn<(path: string) => Promise<unknown>>(async () => {
      throw new ApiError(409, 'conflict', 'exists');
    });
    const enqueue = vi.fn<(sources: Array<{ path: string; size: number }>) => void>();
    const ask = vi.fn<(name: string) => Promise<ConflictDecision>>(async () => ({ action: 'skip', applyAll: false }));
    const count = await queueDroppedTree(treeOf(), '/home/a', new Set(['proj', 'a.txt']), { mkdir, enqueue, ask });

    expect(ask).toHaveBeenCalledTimes(2);
    expect(count).toBe(0);
    expect(enqueue).toHaveBeenCalledWith([]);
  });
});
