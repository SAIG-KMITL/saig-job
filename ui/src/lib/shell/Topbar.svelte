<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import Bell from '~icons/material-symbols/notifications-outline';
  import MenuIcon from '~icons/material-symbols/menu';
  import Search from '~icons/material-symbols/search';
  import { crumbsFor } from '$lib/breadcrumbs';
  import Breadcrumbs from '$lib/components/Breadcrumbs.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Kbd from '$lib/components/Kbd.svelte';
  import { markAllRead, notifications } from '$lib/stores/notifications.svelte';
  import { route } from '$lib/stores/route.svelte';
  import { ui } from '$lib/stores/ui.svelte';

  const crumbs = $derived(crumbsFor(route.current?.kind === 'match' ? route.current.path : '/'));

  function openPalette(): void {
    ui.paletteOpen = true;
  }
</script>

<header class="topbar">
  <div class="left">
    <span class="mobile-only">
      <IconButton label="Open menu" icon={MenuIcon} onclick={() => (ui.drawerOpen = true)} />
    </span>
    <Breadcrumbs items={crumbs} />
  </div>
  <div class="right">
    <button class="search" onclick={openPalette} aria-label="Search or run">
      <Icon icon={Search} size={14} />
      <span class="placeholder">Search or run…</span>
      <Kbd>Ctrl K</Kbd>
    </button>
    <span class="bell">
      <IconButton label="Notifications" icon={Bell} onclick={markAllRead} />
      {#if notifications.unread > 0}<span class="unread" aria-label="{notifications.unread} unread"></span>{/if}
    </span>
  </div>
</header>

<style>
  .topbar {
    position: sticky;
    top: 0;
    z-index: 20;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    height: var(--topbar-h);
    padding: 0 var(--sp-5);
    background: var(--bg);
    border-bottom: 1px solid var(--border);
  }
  .left,
  .right {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-width: 0;
  }
  .search {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    width: 280px;
    height: 32px;
    padding: 0 var(--sp-3);
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 999px;
    color: var(--text-faint);
  }
  .search:hover {
    border-color: var(--border-strong);
  }
  .search:focus-visible {
    box-shadow: var(--focus);
  }
  .placeholder {
    flex: 1;
    text-align: left;
    font-size: var(--fs-sm);
  }
  .bell {
    position: relative;
    display: inline-flex;
  }
  .unread {
    position: absolute;
    top: 4px;
    right: 4px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 0 2px var(--bg);
  }
  .mobile-only {
    display: none;
  }
  @media (max-width: 767px) {
    .topbar {
      padding: 0 var(--sp-3);
    }
    .mobile-only {
      display: inline-flex;
    }
    .search {
      width: auto;
    }
    .placeholder {
      display: none;
    }
  }
</style>
