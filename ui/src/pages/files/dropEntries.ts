// ============================
// Types
// ============================
export interface FsReader {
  readEntries(success: (entries: FsEntry[]) => void, error: (err: unknown) => void): void;
}

export interface FsEntry {
  isFile: boolean;
  isDirectory: boolean;
  name: string;
  file(success: (file: File) => void, error: (err: unknown) => void): void;
  createReader(): FsReader;
}

export interface DroppedFile {
  relPath: string;
  file: File;
}

export interface DroppedTree {
  roots: string[];
  dirs: string[];
  files: DroppedFile[];
}

// ============================
// Helpers
// ============================
function readFile(entry: FsEntry): Promise<File> {
  return new Promise((resolve, reject) => entry.file(resolve, reject));
}

function readBatch(reader: FsReader): Promise<FsEntry[]> {
  return new Promise((resolve, reject) => reader.readEntries(resolve, reject));
}

async function readAll(reader: FsReader): Promise<FsEntry[]> {
  const all: FsEntry[] = [];
  for (let batch = await readBatch(reader); batch.length > 0; batch = await readBatch(reader)) {
    all.push(...batch);
  }
  return all;
}

export function entriesOf(data: DataTransfer): FsEntry[] {
  const items = Array.from(data.items ?? []).filter((item) => item.kind === 'file');
  return items
    .map((item) => (item as unknown as { webkitGetAsEntry?: () => FsEntry | null }).webkitGetAsEntry?.() ?? null)
    .filter((entry): entry is FsEntry => entry !== null);
}

// ============================
// Main logic
// ============================
export async function walkEntry(entry: FsEntry, prefix: string, tree: DroppedTree): Promise<void> {
  const relPath = `${prefix}${entry.name}`;
  if (entry.isFile) {
    tree.files.push({ relPath, file: await readFile(entry) });
    return;
  }
  tree.dirs.push(relPath);
  for (const child of await readAll(entry.createReader())) {
    await walkEntry(child, `${relPath}/`, tree);
  }
}

export async function readDropped(data: DataTransfer): Promise<DroppedTree> {
  const entries = entriesOf(data);
  const tree: DroppedTree = { roots: entries.map((entry) => entry.name), dirs: [], files: [] };
  if (entries.length === 0) {
    tree.roots = Array.from(data.files ?? []).map((file) => file.name);
    tree.files = Array.from(data.files ?? []).map((file) => ({ relPath: file.name, file }));
    return tree;
  }
  for (const entry of entries) {
    await walkEntry(entry, '', tree);
  }
  return tree;
}

export function treeFromFileList(files: ArrayLike<File>): DroppedTree {
  const list = Array.from(files);
  const roots = new Set<string>();
  const dirs = new Set<string>();
  const dropped = list.map((file) => {
    const relPath = file.webkitRelativePath || file.name;
    const parts = relPath.split('/');
    roots.add(parts[0]);
    for (let i = 1; i < parts.length; i++) dirs.add(parts.slice(0, i).join('/'));
    return { relPath, file };
  });
  return { roots: [...roots], dirs: [...dirs], files: dropped };
}
