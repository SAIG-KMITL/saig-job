import type { Crumb } from '$lib/types';

// ============================
// Config
// ============================
export const TRAIL_KEEP_TAIL = 2;

// ============================
// Helpers
// ============================
export function trailParts(items: Crumb[], keepTail = TRAIL_KEEP_TAIL): (Crumb | null)[] {
  if (items.length <= keepTail + 1) return items;
  return [items[0], null, ...items.slice(-keepTail)];
}

export function hiddenLabels(items: Crumb[], keepTail = TRAIL_KEEP_TAIL): string {
  if (items.length <= keepTail + 1) return '';
  return items
    .slice(1, -keepTail)
    .map((crumb) => crumb.label)
    .join(' / ');
}
