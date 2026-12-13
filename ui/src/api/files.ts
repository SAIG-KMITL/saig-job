import { api } from './api';

// ============================
// Types
// ============================
export type EntryType = 'file' | 'dir' | 'link';

export interface FileEntry {
  name: string;
  type: EntryType;
  size: number;
  mtime: number;
  mode: number;
}

export interface ListReply {
  path: string;
  entries: FileEntry[];
}

export interface ReadReply {
  text: string;
  mtime: number;
}

export interface WriteReply {
  mtime: number;
}

// ============================
// Helpers
// ============================
const FILES_PREFIX = '/files';

export function downloadUrl(path: string): string {
  return `/api${FILES_PREFIX}/download?path=${encodeURIComponent(path)}`;
}

// ============================
// Main logic
// ============================
export function listDir(path: string): Promise<ListReply> {
  return api<ListReply>('GET', `${FILES_PREFIX}/list?path=${encodeURIComponent(path)}`);
}

export function readText(path: string): Promise<ReadReply> {
  return api<ReadReply>('GET', `${FILES_PREFIX}/read?path=${encodeURIComponent(path)}`);
}

export function writeText(path: string, text: string, expectedMtime?: number): Promise<WriteReply> {
  return api<WriteReply>('PUT', `${FILES_PREFIX}/write`, { path, text, expected_mtime: expectedMtime });
}

export function makeDir(path: string): Promise<unknown> {
  return api('POST', `${FILES_PREFIX}/mkdir`, { path });
}

export function renamePath(src: string, dst: string): Promise<unknown> {
  return api('POST', `${FILES_PREFIX}/rename`, { src, dst });
}

export function copyPath(src: string, dst: string): Promise<unknown> {
  return api('POST', `${FILES_PREFIX}/copy`, { src, dst });
}

export function deletePaths(paths: string[]): Promise<unknown> {
  return api('POST', `${FILES_PREFIX}/delete`, { paths });
}
