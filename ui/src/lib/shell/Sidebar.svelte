<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import PanelLeftClose from '~icons/material-symbols/left-panel-close-outline';
  import PanelLeftOpen from '~icons/material-symbols/left-panel-open-outline';
  import { isActive, visibleNav, type NavItem } from '$lib/nav';
  import { navigate, route } from '$lib/stores/route.svelte';
  import { currentUser } from '$lib/stores/session.svelte';
  import { toggleSidebar, ui } from '$lib/stores/ui.svelte';
  import Tooltip from '$lib/components/Tooltip.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import GpuMeter from './GpuMeter.svelte';
  import Logo from './Logo.svelte';

  const nav = $derived(visibleNav(currentUser()?.is_admin ?? false));
  const currentPath = $derived(route.current?.kind === 'match' ? route.current.path : '/');
  const collapsed = $derived(ui.sidebarCollapsed);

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

  {#if !collapsed}<GpuMeter />{/if}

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
          <Icon icon={item.icon} size={16} />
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
        <Icon icon={item.icon} size={16} />
        <span class="label">{item.label}</span>
      </a>
    {/if}
  {/snippet}
</aside>

<style>
  .sidebar {
    position: sticky;
    top: 0;
    height: 100vh;
    width: var(--sidebar-w);
    display: flex;
    flex-direction: column;
    background: var(--bg-alt);
    border-right: 1px solid var(--line);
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
    padding: 0 var(--sp-2) 0 var(--sp-3);
    border-bottom: 1px solid var(--line);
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
    padding: var(--sp-2) 0;
    flex: 1;
    align-content: start;
  }
  .item {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    height: 28px;
    padding: 0 var(--sp-3);
    border-left: 3px solid transparent;
    color: var(--text);
    text-decoration: none;
  }
  .item:hover {
    background: color-mix(in srgb, var(--line) 40%, transparent);
  }
  .item.active {
    font-weight: 600;
    background: var(--bg);
    border-left-color: var(--accent);
  }
  .item:focus-visible {
    box-shadow: var(--focus);
  }
  .collapsed .item {
    justify-content: center;
    padding: 0;
    height: 36px;
  }
  .divider {
    height: 1px;
    margin: var(--sp-2) var(--sp-3);
    background: var(--line);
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
