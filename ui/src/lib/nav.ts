import Folder from '~icons/material-symbols/folder-outline';
  import LayoutDashboard from '~icons/material-symbols/dashboard-outline';
  import ListChecks from '~icons/material-symbols/checklist';
  import BookOpen from '~icons/material-symbols/menu-book-outline';
  import CirclePlus from '~icons/material-symbols/add-circle-outline';
  import Shield from '~icons/material-symbols/shield-person-outline';
  import SquareTerminal from '~icons/material-symbols/terminal';
import type { IconComponent } from './types';

export interface NavItem {
  path: string;
  label: string;
  icon: IconComponent;
  adminOnly?: boolean;
}

export const NAV_MAIN: NavItem[] = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard },
  { path: '/jobs', label: 'Jobs', icon: ListChecks },
  { path: '/submit', label: 'New job', icon: CirclePlus },
  { path: '/files', label: 'Files', icon: Folder },
  { path: '/terminal', label: 'Terminal', icon: SquareTerminal },
  { path: '/guide', label: 'Guide', icon: BookOpen },
];

export const NAV_ADMIN: NavItem = { path: '/admin', label: 'Admin', icon: Shield, adminOnly: true };

export function visibleNav(isAdmin: boolean): { main: NavItem[]; admin: NavItem | null } {
  return { main: NAV_MAIN, admin: isAdmin ? NAV_ADMIN : null };
}

export function isActive(itemPath: string, currentPath: string): boolean {
  if (itemPath === '/') return currentPath === '/';
  return currentPath === itemPath || currentPath.startsWith(`${itemPath}/`);
}
