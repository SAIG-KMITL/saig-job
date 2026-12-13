const SIDEBAR_KEY = 'saig.sidebar';
const COLLAPSED = 'collapsed';

export const ui = $state({
  sidebarCollapsed: false,
  drawerOpen: false,
  paletteOpen: false,
  shortcutsOpen: false,
});

export function initSidebar(): void {
  ui.sidebarCollapsed = localStorage.getItem(SIDEBAR_KEY) === COLLAPSED;
}

export function toggleSidebar(): void {
  ui.sidebarCollapsed = !ui.sidebarCollapsed;
  localStorage.setItem(SIDEBAR_KEY, ui.sidebarCollapsed ? COLLAPSED : 'expanded');
}
