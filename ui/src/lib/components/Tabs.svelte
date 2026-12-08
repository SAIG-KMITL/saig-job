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
    gap: var(--sp-1);
    border-bottom: 1px solid var(--border);
  }
  .tab {
    height: 36px;
    padding: 0 var(--sp-3);
    border: 0;
    border-bottom: 2px solid transparent;
    margin-bottom: -1px;
    background: none;
    color: var(--text-muted);
    font-weight: 600;
  }
  .tab:hover {
    color: var(--text);
  }
  .tab.active {
    color: var(--accent);
    border-bottom-color: var(--accent);
  }
  .tab:focus-visible {
    box-shadow: var(--focus);
    border-radius: var(--r-sm);
  }
</style>
