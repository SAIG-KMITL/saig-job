<script lang="ts">
  import type { Tab } from '$lib/api/types';

  // ============================
  // Types
  // ============================
  interface Props {
    tabs: Tab[];
    active?: string;
    onchange?: (id: string) => void;
    underline?: boolean;
  }

  let { tabs, active = $bindable(tabs[0]?.id ?? ''), onchange, underline = false }: Props = $props();

  // ============================
  // Main logic
  // ============================
  function select(id: string): void {
    active = id;
    onchange?.(id);
  }

  function onKeydown(event: KeyboardEvent): void {
    const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (step === 0) return;
    const index = tabs.findIndex((tab) => tab.id === active);
    const next = tabs[(index + step + tabs.length) % tabs.length];
    select(next.id);
  }
</script>

<div class="tabs" class:underline role="tablist" tabindex="-1" onkeydown={onKeydown}>
  {#each tabs as tab (tab.id)}
    <button
      type="button"
      role="tab"
      class="tab"
      class:active={active === tab.id}
      aria-selected={active === tab.id}
      tabindex={active === tab.id ? 0 : -1}
      onclick={() => select(tab.id)}
    >
      {tab.label}
    </button>
  {/each}
</div>

<style>
  .tabs {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .tab {
    height: 32px;
    padding: 0 var(--sp-4);
    border: 1.5px solid var(--brand-strong);
    border-radius: var(--r-pill);
    background: transparent;
    color: var(--brand-body);
    font-size: var(--fs-sm);
    transition:
      background-color var(--t-fast),
      border-color var(--t-fast),
      color var(--t-fast);
  }
  .tab:hover {
    background: var(--brand-wash);
  }
  .tab.active,
  .tab.active:hover {
    background: var(--brand-strong);
    color: var(--accent-fg);
  }
  :global([data-theme='dark']) .tab {
    border-color: var(--brand-line);
    color: var(--text-muted);
  }
  :global([data-theme='dark']) .tab.active {
    border-color: var(--brand-strong);
    color: var(--accent-fg);
  }
  .tabs.underline {
    gap: var(--sp-5);
    border-bottom: 1px solid var(--brand-line);
  }
  .tabs.underline .tab {
    height: 40px;
    padding: 0;
    border: 0;
    border-bottom: 2px solid transparent;
    margin-bottom: -1px;
    border-radius: 0;
    background: none;
    font-size: var(--fs-md);
  }
  .tabs.underline .tab.active {
    background: none;
    border-bottom-color: var(--brand);
    color: var(--brand-title);
    font-weight: 600;
  }
  .tab:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
