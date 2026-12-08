import { Folder, LayoutDashboard, ListChecks, BookOpen, CirclePlus, Shield, SquareTerminal } from 'lucide-svelte';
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
