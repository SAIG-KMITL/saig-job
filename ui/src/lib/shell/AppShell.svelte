<script lang="ts">
  import type { Snippet } from 'svelte';
  import { ui } from '$lib/stores/ui.svelte';
  import Sidebar from './Sidebar.svelte';
  import Topbar from './Topbar.svelte';

  let { full = false, children }: { full?: boolean; children: Snippet } = $props();
</script>

<div class="shell" class:collapsed={ui.sidebarCollapsed}>
  <Sidebar />
  {#if ui.drawerOpen}
    <button class="scrim" aria-label="Close menu" onclick={() => (ui.drawerOpen = false)}></button>
  {/if}
  <div class="main">
    <Topbar />
    <main class="content" class:full>
      {@render children()}
    </main>
  </div>
</div>

<style>
  .shell {
    display: grid;
    grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
    min-height: 100vh;
  }
  .shell.collapsed {
    grid-template-columns: var(--sidebar-w-collapsed) minmax(0, 1fr);
  }
  .main {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .content {
    flex: 1;
    width: 100%;
    max-width: 1280px;
    margin: 0 auto;
    padding: var(--sp-5);
  }
  .content.full {
    max-width: none;
    padding: 0;
    display: flex;
    flex-direction: column;
  }
  .scrim {
    display: none;
  }
  @media (max-width: 767px) {
    .shell,
    .shell.collapsed {
      grid-template-columns: minmax(0, 1fr);
    }
    .content {
      padding: var(--sp-4);
    }
    .scrim {
      display: block;
      position: fixed;
      inset: 0;
      z-index: 39;
      border: 0;
      background: rgb(0 0 0 / 0.45);
    }
  }
</style>
