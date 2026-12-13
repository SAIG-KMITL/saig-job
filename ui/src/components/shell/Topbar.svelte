<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import Bell from '~icons/material-symbols/notifications-outline';
  import MenuIcon from '~icons/material-symbols/menu';
  import Search from '~icons/material-symbols/search';
  import DarkMode from '~icons/material-symbols/dark-mode-outline';
  import LightMode from '~icons/material-symbols/light-mode-outline';
  import { theme, toggleTheme } from '$lib/stores/theme.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Kbd from '$lib/components/Kbd.svelte';
  import { markAllRead, notifications } from '$lib/stores/notifications.svelte';
  import { route } from '$lib/stores/route.svelte';
  import { ui } from '$lib/stores/ui.svelte';

  const title = $derived(route.current?.kind === 'match' ? route.current.route.meta.title : '');

  function openPalette(): void {
    ui.paletteOpen = true;
  }
</script>

<header class="head">
  <div class="left">
    <span class="mobile-only">
      <IconButton label="Open menu" icon={MenuIcon} onclick={() => (ui.drawerOpen = true)} />
    </span>
    <h1 class="title">{title}</h1>
  </div>
  <div class="right">
    <button type="button" class="search" onclick={openPalette} aria-label="Search or run">
      <Icon icon={Search} size={18} />
      <span class="placeholder">Search</span>
      <Kbd>Ctrl K</Kbd>
    </button>
    <IconButton
      label={theme.value === 'dark' ? 'Use light theme' : 'Use dark theme'}
      icon={theme.value === 'dark' ? LightMode : DarkMode}
      onclick={toggleTheme}
    />
    <span class="bell">
      <IconButton label="Notifications" icon={Bell} onclick={markAllRead} />
      {#if notifications.unread > 0}<span class="unread" aria-label="{notifications.unread} unread"></span>{/if}
    </span>
  </div>
</header>

<style>
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-4);
    min-height: 40px;
    margin-bottom: var(--sp-5);
  }
  .left,
  .right {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-width: 0;
  }
  .title {
    overflow: hidden;
    font-size: var(--fs-xl);
    font-weight: 700;
    line-height: 1.2;
    color: var(--brand-title);
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .search {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    width: 260px;
    height: 40px;
    padding: 0 var(--sp-4);
    background: var(--panel);
    border: 1.5px solid var(--brand-strong);
    border-radius: var(--r-pill);
    color: var(--brand-body);
  }
  :global([data-theme='dark']) .search {
    border-color: var(--brand-line);
    color: var(--text-muted);
  }
  .search:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .placeholder {
    flex: 1;
    text-align: left;
    font-size: var(--fs-md);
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
    background: var(--brand);
  }
  .mobile-only {
    display: none;
  }
  @media (max-width: 767px) {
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
