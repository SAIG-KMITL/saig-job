<script lang="ts">
  import type { Snippet } from 'svelte';
  import { glide } from '$lib/components/motion';
  import { ui } from '$lib/stores/ui.svelte';
  import { route } from '$lib/stores/route.svelte';
  import Sidebar from './Sidebar.svelte';
  import Topbar from './Topbar.svelte';

  let { full = false, children }: { full?: boolean; children: Snippet } = $props();
</script>

<div class="shell" class:collapsed={ui.sidebarCollapsed}>
  <Sidebar />
  {#if ui.drawerOpen}
    <button class="scrim" aria-label="Close menu" onclick={() => (ui.drawerOpen = false)}></button>
  {/if}
  <div class="panel">
    <Topbar />
    <main class="content" class:full>
      {#key route.current}
        <div class="page" in:glide={{ token: '--t-med', y: 6 }}>
          {@render children()}
        </div>
      {/key}
    </main>
  </div>
</div>

<style>
  .shell {
    display: grid;
    grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
    gap: var(--sp-4);
    height: 100vh;
    padding: var(--sp-3);
    background: var(--page);
    transition: grid-template-columns var(--t-med) var(--ease-out);
  }
  .page {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
  }
  .shell.collapsed {
    grid-template-columns: var(--sidebar-w-collapsed) minmax(0, 1fr);
  }
  .panel {
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    padding: var(--sp-5) 32px 32px;
    background: var(--panel);
    border-radius: var(--r-panel);
  }
  .content {
    flex: 1;
    width: 100%;
    max-width: 1200px;
    min-height: 0;
    overflow: auto;
  }
  .content.full {
    max-width: none;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }
  .scrim {
    display: none;
  }
  @media (max-width: 767px) {
    .shell,
    .shell.collapsed {
      grid-template-columns: minmax(0, 1fr);
      gap: 0;
    }
    .panel {
      padding: var(--sp-4);
      border-radius: 16px;
    }
    .scrim {
      display: block;
      position: fixed;
      inset: 0;
      z-index: 39;
      border: 0;
      background: color-mix(in srgb, var(--text) 45%, transparent);
    }
  }
</style>
