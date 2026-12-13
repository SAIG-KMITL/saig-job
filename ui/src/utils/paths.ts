import type { FileEntry } from '$lib/api/types';

// ============================
// Config
// ============================

const ROOT = '/';
const SEPARATOR = '/';

// ============================
// Main logic
// ============================

export function parentPath(path: string): string {
  const trimmed = path.length > 1 ? path.replace(/\/+$/, '') : path;
  const index = trimmed.lastIndexOf(SEPARATOR);
  if (index <= 0) return ROOT;
  return trimmed.slice(0, index);
}

export function joinPath(dir: string, name: string): string {
  return dir.endsWith(SEPARATOR) ? `${dir}${name}` : `${dir}${SEPARATOR}${name}`;
}

export function matchesExt(name: string, ext: string[] | undefined): boolean {
  if (!ext || ext.length === 0) return true;
  const lower = name.toLowerCase();
  return ext.some((item) => lower.endsWith(item.toLowerCase()));
}

export function visibleEntries(entries: FileEntry[], ext: string[] | undefined): FileEntry[] {
  return entries
    .filter((entry) => entry.type !== 'file' || matchesExt(entry.name, ext))
    .sort((a, b) => Number(b.type === 'dir') - Number(a.type === 'dir') || a.name.localeCompare(b.name));
}

export function relativePath(base: string, path: string): string {
  const prefix = base.endsWith(SEPARATOR) ? base : `${base}${SEPARATOR}`;
  return path.startsWith(prefix) ? path.slice(prefix.length) : path;
}
