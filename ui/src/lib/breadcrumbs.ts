import type { Crumb } from './types';
import { NAV_ADMIN, NAV_MAIN } from './nav';

export function crumbsFor(path: string): Crumb[] {
  if (path === '/') return [{ label: 'Dashboard' }];
  const parts = path.split('/').filter(Boolean);
  const first = [...NAV_MAIN, NAV_ADMIN].find((item) => item.path === `/${parts[0]}`);
  const root: Crumb = { label: first?.label ?? parts[0], href: `/${parts[0]}` };
  const rest = parts.slice(1).map((part): Crumb => ({ label: decodeURIComponent(part) }));
  return rest.length ? [root, ...rest] : [{ label: root.label }];
}
