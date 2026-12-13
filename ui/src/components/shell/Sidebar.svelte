<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import Menu from '$lib/components/Menu.svelte';
  import Tooltip from '$lib/components/Tooltip.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Bell from '~icons/material-symbols/notifications-active-outline';
  import Keyboard from '~icons/material-symbols/keyboard-outline';
  import LogOut from '~icons/material-symbols/logout';
  import Moon from '~icons/material-symbols/dark-mode-outline';
  import PanelLeftClose from '~icons/material-symbols/left-panel-close-outline';
  import PanelLeftOpen from '~icons/material-symbols/left-panel-open-outline';
  import Sun from '~icons/material-symbols/light-mode-outline';
  import { logout } from '$lib/api/auth';
  import { isActive, visibleNav, type NavItem } from '$lib/app/nav';
  import { requestBrowserNotifications } from '$lib/stores/notifications.svelte';
  import { navigate, route } from '$lib/stores/route.svelte';
  import { currentUser } from '$lib/stores/session.svelte';
  import { theme, toggleTheme } from '$lib/stores/theme.svelte';
  import { toggleSidebar, ui } from '$lib/stores/ui.svelte';
  import type { MenuItem } from '$lib/api/types';
  import GpuMeter from './GpuMeter.svelte';
  import Logo from './Logo.svelte';

  const nav = $derived(visibleNav(currentUser()?.is_admin ?? false));
  const currentPath = $derived(route.current?.kind === 'match' ? route.current.path : '/');
  const user = $derived(currentUser());
  const collapsed = $derived(ui.sidebarCollapsed);

  let navEl = $state<HTMLElement | undefined>();
  let mark = $state({ x: 0, y: 0, w: 0, h: 0, shown: false });

  function measure(): void {
    const el = navEl?.querySelector<HTMLElement>('.item.active');
    if (!el || !navEl) {
      mark = { x: 0, y: 0, w: 0, h: 0, shown: false };
      return;
    }
    const box = el.getBoundingClientRect();
    const origin = navEl.getBoundingClientRect();
    mark = { x: box.left - origin.left, y: box.top - origin.top, w: box.width, h: box.height, shown: true };
  }

  $effect(() => {
    void [currentPath, collapsed, navEl];
    measure();
  });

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
    { label: 'Notifications', icon: Bell, onselect: enableNotifications },
  ]);

  function closeDrawer(): void {
    ui.drawerOpen = false;
  }

  function go(path: string): void {
    closeDrawer();
    navigate(path);
  }
</script>

<aside class="sidebar" class:collapsed class:open={ui.drawerOpen} ontransitionend={measure}>
  <div class="top">
    <Logo compact={collapsed} />
  </div>
  <div class="rule">
    <span class="collapse">
      <IconButton
        label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        icon={collapsed ? PanelLeftOpen : PanelLeftClose}
        onclick={toggleSidebar}
      />
    </span>
  </div>

  <nav class="nav" aria-label="Main" bind:this={navEl}>
    <span
      class="indicator"
      class:shown={mark.shown}
      aria-hidden="true"
      style:transform="translate({mark.x}px, {mark.y}px)"
      style:width="{mark.w}px"
      style:height="{mark.h}px"
    ></span>
    {#each nav.main as item (item.path)}
      {@render link(item)}
    {/each}
    {#if nav.admin}
      {@render link(nav.admin)}
    {/if}
  </nav>

  <div class="bottom">
    {#if !collapsed}<GpuMeter />{/if}
    <div class="rule"></div>
    <button type="button" class="logout" onclick={leave}>
      <Icon icon={LogOut} size={18} />
      {#if !collapsed}<span>Log out</span>{/if}
    </button>
    <Menu label="User menu" items={menuItems} align="left" up>
      {#snippet trigger()}
        <span class="chip">
          <span class="avatar" aria-hidden="true">{user?.name.slice(0, 1).toUpperCase() ?? '?'}</span>
          {#if !collapsed}
            <span class="who">
              <span class="name">{user?.name ?? ''}</span>
              {#if user?.is_admin}<span class="tag">admin</span>{/if}
            </span>
          {/if}
        </span>
      {/snippet}
    </Menu>
  </div>

  {#snippet link(item: NavItem)}
    {@const active = isActive(item.path, currentPath)}
    {#if collapsed}
      <Tooltip text={item.label} side="right">
        <a
          class="item"
          class:active
          href={`#${item.path}`}
          aria-current={active ? 'page' : undefined}
          aria-label={item.label}
          onclick={closeDrawer}
        >
          <Icon icon={item.icon} size={22} />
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
        <Icon icon={item.icon} size={22} />
        <span class="label">{item.label}</span>
      </a>
    {/if}
  {/snippet}
</aside>

<style>
  .sidebar {
    position: sticky;
    top: var(--sp-3);
    height: calc(100vh - 2 * var(--sp-3));
    width: var(--sidebar-w);
    display: flex;
    flex-direction: column;
    padding: var(--sp-4);
    background: var(--panel);
    border-radius: var(--r-panel);
    overflow: hidden;
    transition: width var(--t-med) var(--ease-out);
  }
  .sidebar.collapsed {
    width: var(--sidebar-w-collapsed);
    padding: var(--sp-3) var(--sp-2);
    overflow: visible;
    z-index: 20;
  }
  .top {
    display: flex;
    justify-content: center;
    padding: var(--sp-2) 0;
  }
  .rule {
    position: relative;
    height: 1px;
    margin: var(--sp-2) 0;
    background: var(--brand-line);
  }
  .collapse {
    position: absolute;
    right: -4px;
    top: 50%;
    transform: translateY(-50%);
    background: color-mix(in srgb, var(--brand-strong) 12%, var(--panel));
    border: 1px solid var(--brand-strong);
    border-radius: var(--r-pill);
    color: var(--brand-strong);
  }
  .sidebar.collapsed .collapse {
    right: auto;
    left: 50%;
    transform: translate(-50%, -50%);
  }
  .collapse :global(.icon-btn) {
    color: var(--brand-strong);
  }
  .collapse :global(.icon-btn:hover) {
    background: color-mix(in srgb, var(--brand-strong) 16%, transparent);
    color: var(--brand-strong);
  }
  .nav {
    display: grid;
    gap: 2px;
    align-content: start;
    position: relative;
    flex: 1;
    min-height: 0;
    margin-top: var(--sp-2);
  }
  .sidebar:not(.collapsed) .nav {
    overflow-y: auto;
    scrollbar-width: thin;
  }
  .indicator {
    position: absolute;
    top: 0;
    left: 0;
    border-radius: var(--r-item);
    background: var(--brand-subtle);
    opacity: 0;
    pointer-events: none;
    transition:
      transform var(--t-med) var(--ease-out),
      width var(--t-med) var(--ease-out),
      height var(--t-med) var(--ease-out),
      opacity var(--t-fast);
  }
  .indicator.shown {
    opacity: 1;
  }
  .item {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    height: 40px;
    padding: 0 var(--sp-3);
    border-radius: var(--r-item);
    color: var(--brand-strong);
    font-size: var(--fs-md);
    font-weight: 500;
    text-decoration: none;
    position: relative;
    z-index: 1;
    transition:
      background-color var(--t-fast),
      color var(--t-fast),
      transform var(--t-fast);
  }
  .item:hover {
    background: var(--brand-wash);
  }
  .item.active:hover {
    background: none;
  }
  .item:active {
    transform: scale(0.97);
  }
  .item:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .collapsed .item {
    justify-content: center;
    padding: 0;
    width: 40px;
    margin: 0 auto;
  }
  .bottom {
    display: grid;
    gap: var(--sp-2);
    padding-top: var(--sp-3);
  }
  .logout {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    height: 36px;
    padding: 0 var(--sp-3);
    border: 0;
    border-radius: var(--r-item);
    background: transparent;
    color: var(--bad-text);
    font-size: var(--fs-md);
  }
  .logout {
    transition:
      background-color var(--t-fast),
      transform var(--t-fast);
  }
  .logout:hover {
    background: var(--brand-wash);
  }
  .logout:active {
    transform: scale(0.97);
  }
  .chip {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    width: 100%;
    min-width: 0;
    padding: var(--sp-1);
    border-radius: var(--r-item);
  }
  .avatar {
    display: grid;
    place-items: center;
    width: 32px;
    height: 32px;
    flex: none;
    border-radius: 50%;
    background: var(--brand-subtle);
    color: var(--brand-strong);
    font-weight: 600;
    font-size: var(--fs-sm);
  }
  .who {
    display: grid;
    min-width: 0;
  }
  .name {
    overflow: hidden;
    font-weight: 600;
    color: var(--brand-title);
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .tag {
    font-size: var(--fs-sm);
    color: var(--text-caption);
  }
  .label {
    white-space: nowrap;
  }
  @media (max-width: 767px) {
    .sidebar {
      position: fixed;
      top: var(--sp-3);
      left: var(--sp-3);
      z-index: 40;
      width: var(--sidebar-w);
      transform: translateX(calc(-100% - var(--sp-3)));
    }
    .sidebar.open {
      transform: none;
    }
    .collapse {
      display: none;
    }
  }
</style>
