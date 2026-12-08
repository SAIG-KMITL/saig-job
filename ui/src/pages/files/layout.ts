// ============================
// Config
// ============================
export const PLACES_BREAKPOINT = 900;
export const PERMS_BREAKPOINT = 900;
export const MODIFIED_BREAKPOINT = 700;
export const FILTER_WIDTH = 220;

// ============================
// Types
// ============================
export type OptionalColumn = 'modified' | 'mode';

// ============================
// Helpers
// ============================
export function isCompactLayout(width: number): boolean {
  return width < PLACES_BREAKPOINT;
}

export function hiddenColumnsFor(width: number): OptionalColumn[] {
  const hidden: OptionalColumn[] = [];
  if (width < PERMS_BREAKPOINT) hidden.push('mode');
  if (width < MODIFIED_BREAKPOINT) hidden.push('modified');
  return hidden;
}

export function fitsFilter(rowWidth: number, othersWidth: number): boolean {
  return rowWidth - othersWidth >= FILTER_WIDTH;
}
