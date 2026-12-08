<script lang="ts">
  import type { Tab } from '$lib/types';

  interface Props {
    tabs: Tab[];
    active?: string;
    onchange?: (id: string) => void;
  }

  let { tabs, active = $bindable(tabs[0]?.id ?? ''), onchange }: Props = $props();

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

<div class="tabs" role="tablist" tabindex="-1" onkeydown={onKeydown}>
  {#each tabs as tab (tab.id)}
    <button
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
    background: var(--panel);
    color: var(--brand-body);
    font-size: var(--fs-sm);
  }
  .tab:hover {
    background: var(--brand-wash);
  }
  .tab.active {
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
  .tab:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
