import type { FileEntry } from '$lib/api/files';
import { isHiddenName } from './paths';

// ============================
// Config
// ============================
const SIZE_UNITS = ['B', 'KB', 'MB', 'GB', 'TB'];
const SIZE_STEP = 1024;
const MINUTE_S = 60;
const HOUR_S = 3600;
const DAY_S = 86400;
const MS_PER_S = 1000;

// ============================
// Helpers
// ============================
export function formatSize(bytes: number): string {
  let value = bytes;
  let unit = 0;
  while (value >= SIZE_STEP && unit < SIZE_UNITS.length - 1) {
    value /= SIZE_STEP;
    unit++;
  }
  const digits = unit === 0 ? 0 : 1;
  return `${value.toFixed(digits)} ${SIZE_UNITS[unit]}`;
}

export function formatRelative(mtimeS: number, nowMs: number): string {
  const diff = Math.max(0, Math.floor(nowMs / MS_PER_S - mtimeS));
  if (diff < MINUTE_S) return 'just now';
  if (diff < HOUR_S) return `${Math.floor(diff / MINUTE_S)} min ago`;
  if (diff < DAY_S) return `${Math.floor(diff / HOUR_S)} h ago`;
  return `${Math.floor(diff / DAY_S)} d ago`;
}

export function formatExact(mtimeS: number): string {
  return new Date(mtimeS * MS_PER_S).toLocaleString();
}

export function isDir(entry: FileEntry): boolean {
  return entry.type === 'dir';
}

// ============================
// Main logic
// ============================
export function sortEntries(entries: FileEntry[]): FileEntry[] {
  return [...entries].sort((a, b) => {
    if (isDir(a) !== isDir(b)) return isDir(a) ? -1 : 1;
    return a.name.localeCompare(b.name, undefined, { numeric: true, sensitivity: 'base' });
  });
}

export interface EntryFilter {
  query: string;
  showHidden: boolean;
}

export function filterEntries(entries: FileEntry[], filter: EntryFilter): FileEntry[] {
  const needle = filter.query.trim().toLowerCase();
  return entries.filter((entry) => {
    if (!filter.showHidden && isHiddenName(entry.name)) return false;
    return needle === '' || entry.name.toLowerCase().includes(needle);
  });
}

export function visibleEntries(entries: FileEntry[], filter: EntryFilter): FileEntry[] {
  return sortEntries(filterEntries(entries, filter));
}

const MODE_BITS = 'rwxrwxrwx';
const MODE_MASK = 0o777;
const OCTAL_RADIX = 8;
const OCTAL_WIDTH = 3;
const TYPE_PREFIX: Record<FileEntry['type'], string> = { file: '', dir: 'd', link: 'l' };
const EDGE_SPACES = /^ +| +$/g;
const VISIBLE_SPACE = '␣';

export function formatMode(mode: number, type: FileEntry['type']): string {
  const bits = mode & MODE_MASK;
  let symbolic = '';
  for (let i = 0; i < MODE_BITS.length; i++) {
    symbolic += bits & (1 << (MODE_BITS.length - 1 - i)) ? MODE_BITS[i] : '-';
  }
  return TYPE_PREFIX[type] + symbolic;
}

export function formatOctal(mode: number): string {
  return (mode & MODE_MASK).toString(OCTAL_RADIX).padStart(OCTAL_WIDTH, '0');
}

export function showEdgeSpaces(name: string): string {
  return name.replace(EDGE_SPACES, (run) => VISIBLE_SPACE.repeat(run.length));
}
