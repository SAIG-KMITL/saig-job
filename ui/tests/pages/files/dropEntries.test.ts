import { describe, expect, it } from 'vitest';
import { type FsEntry, readDropped, treeFromFileList } from '../../../src/pages/files/dropEntries';

function fileEntry(name: string, body: string): FsEntry {
  const file = new File([body], name);
  return {
    isFile: true,
    isDirectory: false,
    name,
    file: (success) => success(file),
    createReader: () => {
      throw new Error('not a dir');
    },
  };
}

function dirEntry(name: string, children: FsEntry[], batchSize = 1): FsEntry {
  return {
    isFile: false,
    isDirectory: true,
    name,
    file: () => {
      throw new Error('not a file');
    },
    createReader: () => {
      let pending = [...children];
      return {
        readEntries: (success) => {
          const batch = pending.slice(0, batchSize);
          pending = pending.slice(batchSize);
          success(batch);
        },
      };
    },
  };
}

function transferOf(entries: FsEntry[]): DataTransfer {
  const items = entries.map((entry) => ({ kind: 'file', webkitGetAsEntry: () => entry }));
  return { items, files: [] } as unknown as DataTransfer;
}

describe('readDropped', () => {
  it('walks dropped folders recursively, keeping empty folders and relative paths', async () => {
    const tree = await readDropped(
      transferOf([
        dirEntry(
          'proj',
          [fileEntry('a.py', 'x'), dirEntry('data', [fileEntry('b.csv', 'y')]), dirEntry('empty', [])],
          1,
        ),
        fileEntry('loose.txt', 'z'),
      ]),
    );
    expect(tree.roots).toEqual(['proj', 'loose.txt']);
    expect(tree.dirs.sort()).toEqual(['proj', 'proj/data', 'proj/empty']);
    expect(tree.files.map((item) => item.relPath).sort()).toEqual(['loose.txt', 'proj/a.py', 'proj/data/b.csv']);
  });

  it('falls back to the plain file list when no entries are offered', async () => {
    const file = new File(['q'], 'plain.bin');
    const tree = await readDropped({ items: [], files: [file] } as unknown as DataTransfer);
    expect(tree.files).toEqual([{ relPath: 'plain.bin', file }]);
    expect(tree.roots).toEqual(['plain.bin']);
  });
});

describe('treeFromFileList', () => {
  it('derives roots and parent folders from a folder picker selection', () => {
    const picked = new File(['1'], 'x.py');
    Object.defineProperty(picked, 'webkitRelativePath', { value: 'proj/sub/x.py' });
    const tree = treeFromFileList([picked]);
    expect(tree.roots).toEqual(['proj']);
    expect(tree.dirs).toEqual(['proj', 'proj/sub']);
    expect(tree.files[0].relPath).toBe('proj/sub/x.py');
  });
});
