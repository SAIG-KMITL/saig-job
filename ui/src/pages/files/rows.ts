import type { FileEntry } from '$lib/api/files';

// ============================
// Types
// ============================
export interface RowHandlers {
  click(entry: FileEntry, event: MouseEvent): void;
  open(entry: FileEntry): void;
  context(entry: FileEntry, x: number, y: number): void;
  more(entry: FileEntry, rect: DOMRect): void;
  dragStart(entry: FileEntry, event: DragEvent): void;
  dragOver(entry: FileEntry, event: DragEvent): void;
  dragLeave(entry: FileEntry): void;
  drop(entry: FileEntry, event: DragEvent): void;
  toggle(entry: FileEntry): void;
  selectAll(): void;
  clear(): void;
}
