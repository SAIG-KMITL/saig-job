import type { Crumb } from '$lib/api/types';
import { crumbsFor, filesHref } from './paths';

// ============================
// Config
// ============================
export const TRAIL_KEEP_TAIL = 2;
const ROOT_LABEL = '/';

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

export function trailCrumbs(path: string): Crumb[] {
  const items = crumbsFor(path).map((crumb) => ({ label: crumb.label, href: `#${filesHref(crumb.path)}` }));
  return items.length > 0 ? items : [{ label: ROOT_LABEL }];
}
