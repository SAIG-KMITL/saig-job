<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import Bell from '~icons/material-symbols/notifications-outline';
  import LogOut from '~icons/material-symbols/logout';
  import Keyboard from '~icons/material-symbols/keyboard-outline';
  import Moon from '~icons/material-symbols/dark-mode-outline';
  import PanelLeftClose from '~icons/material-symbols/left-panel-close-outline';
  import PanelLeftOpen from '~icons/material-symbols/left-panel-open-outline';
  import Sun from '~icons/material-symbols/light-mode-outline';
  import BellRing from '~icons/material-symbols/notifications-active-outline';
  import { logout } from '$lib/auth';
  import { isActive, visibleNav, type NavItem } from '$lib/nav';
  import { requestBrowserNotifications } from '$lib/stores/notifications.svelte';
  import { navigate, route } from '$lib/stores/route.svelte';
  import { currentUser } from '$lib/stores/session.svelte';
  import { theme, toggleTheme } from '$lib/stores/theme.svelte';
  import { toggleSidebar, ui } from '$lib/stores/ui.svelte';
  import Tooltip from '$lib/components/Tooltip.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Menu from '$lib/components/Menu.svelte';
  import type { MenuItem } from '$lib/types';
  import GpuMeter from './GpuMeter.svelte';
  import Logo from './Logo.svelte';

  const nav = $derived(visibleNav(currentUser()?.is_admin ?? false));
  const currentPath = $derived(route.current?.kind === 'match' ? route.current.path : '/');
  const user = $derived(currentUser());
  const collapsed = $derived(ui.sidebarCollapsed);

  async function leave(): Promise<void> {
    await logout();
    navigate('/login', true);
  }

  async function enableNotifications(): Promise<void> {
    await requestBrowserNotifications();
  }

  const menuItems = $derived<MenuItem[]>([
    { label: 'Theme', icon: theme.value === 'dark' ? Sun : Moon, hint: theme.value, onselect: toggleTheme },
    { label: 'Shortcuts', icon: Keyboard, hint: '?', onselect: () => (ui.shortcutsOpen = true) },
    { label: 'Notifications', icon: BellRing, onselect: enableNotifications },
    { label: 'Log out', icon: LogOut, danger: true, onselect: leave },
  ]);

  function closeDrawer(): void {
    ui.drawerOpen = false;
  }

  function go(path: string): void {
    closeDrawer();
    navigate(path);
  }
</script>

<aside class="sidebar" class:collapsed class:open={ui.drawerOpen}>
  <div class="top">
    <Logo compact={collapsed} />
    <span class="collapse">
      <IconButton
        label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        icon={collapsed ? PanelLeftOpen : PanelLeftClose}
        onclick={toggleSidebar}
      />
    </span>
  </div>

  <nav class="nav" aria-label="Main">
    {#each nav.main as item (item.path)}
      {@render link(item)}
    {/each}
    {#if nav.admin}
      <div class="divider" role="separator"></div>
      {@render link(nav.admin)}
    {/if}
  </nav>

  {#snippet link(item: NavItem)}
    {@const active = isActive(item.path, currentPath)}
    {#if collapsed}
      <Tooltip text={item.label}>
        <a
          class="item"
          class:active
          href={`#${item.path}`}
          aria-current={active ? 'page' : undefined}
          aria-label={item.label}
          onclick={closeDrawer}
        >
          <Icon icon={item.icon} size={18} />
        </a>
      </Tooltip>
    {:else}
      <a
        class="item"
        class:active
        href={`#${item.path}`}
        aria-current={active ? 'page' : undefined}
        onclick={(event) => {
          event.preventDefault();
          go(item.path);
        }}
      >
        <Icon icon={item.icon} size={18} />
        <span class="label">{item.label}</span>
      </a>
    {/if}
  {/snippet}

  <div class="bottom">
    <GpuMeter />
    <div class="me">
      <Menu label="User menu" items={menuItems} align="left" up>
        {#snippet trigger()}
          <span class="chip">
            <span class="avatar" aria-hidden="true">{user?.name.slice(0, 1).toUpperCase() ?? '?'}</span>
            {#if !collapsed}
              <span class="name">{user?.name ?? ''}</span>
              {#if user?.is_admin}<span class="tag">admin</span>{/if}
            {/if}
          </span>
        {/snippet}
      </Menu>
    </div>
  </div>
</aside>

<style>
  .sidebar {
    position: sticky;
    top: 0;
    height: 100vh;
    width: var(--sidebar-w);
    display: flex;
    flex-direction: column;
    background: var(--surface);
    border-right: 1px solid var(--border);
    overflow: hidden;
  }
  .sidebar.collapsed {
    width: var(--sidebar-w-collapsed);
  }
  .top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: var(--topbar-h);
    padding: 0 var(--sp-3) 0 var(--sp-4);
    border-bottom: 1px solid var(--border);
  }
  .collapsed .top {
    justify-content: center;
    padding: 0;
    flex-direction: column;
    height: auto;
    min-height: var(--topbar-h);
    gap: var(--sp-2);
  }
  .nav {
    display: grid;
    gap: 2px;
    padding: var(--sp-3) var(--sp-2);
    flex: 1;
    align-content: start;
  }
  .item {
    display: flex;
    align-items: center;
    gap: 10px;
    height: 36px;
    padding: 0 12px;
    border-radius: var(--r-md);
    color: var(--text-muted);
    text-decoration: none;
    font-weight: 500;
  }
  .item:hover {
    background: var(--surface-2);
    color: var(--text);
  }
  .item.active {
    background: var(--accent-soft);
    color: var(--accent);
  }
  .item:focus-visible {
    box-shadow: var(--focus);
  }
  .collapsed .item {
    justify-content: center;
    padding: 0;
    width: 40px;
    margin: 0 auto;
  }
  .divider {
    height: 1px;
    margin: var(--sp-2) var(--sp-1);
    background: var(--border);
  }
  .bottom {
    border-top: 1px solid var(--border);
    padding-bottom: var(--sp-2);
  }
  .me {
    padding: var(--sp-2);
  }
  .chip {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    width: 100%;
    min-width: 0;
    padding: var(--sp-1);
    border-radius: var(--r-md);
  }
  .chip:hover {
    background: var(--surface-2);
  }
  .avatar {
    display: grid;
    place-items: center;
    width: 28px;
    height: 28px;
    flex: none;
    border-radius: 50%;
    background: var(--accent-soft);
    color: var(--accent);
    font-weight: 600;
    font-size: var(--fs-sm);
  }
  .name {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .tag {
    padding: 0 6px;
    border-radius: 999px;
    font-size: var(--fs-xs);
    color: var(--warn);
    background: var(--warn-soft);
  }
  .label {
    white-space: nowrap;
  }
  @media (max-width: 767px) {
    .sidebar {
      position: fixed;
      top: 0;
      left: 0;
      z-index: 40;
      width: var(--sidebar-w);
      transform: translateX(-100%);
      transition: transform var(--dur) var(--ease);
    }
    .sidebar.open {
      transform: none;
      box-shadow: var(--shadow);
    }
    .collapse {
      display: none;
    }
  }
</style>
