<script lang="ts">
  import type { Tab } from '$lib/types';

  // ============================
  // Config
  // ============================
  const UNDERLINE_PX = 2;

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

  let container = $state<HTMLDivElement | undefined>();
  let mark = $state({ x: 0, y: 0, w: 0, h: 0, shown: false });

  function measure(): void {
    const el = container?.querySelector<HTMLElement>('.tab.active');
    if (!el) {
      mark = { x: 0, y: 0, w: 0, h: 0, shown: false };
      return;
    }
    const y = underline ? el.offsetTop + el.offsetHeight - UNDERLINE_PX : el.offsetTop;
    const h = underline ? UNDERLINE_PX : el.offsetHeight;
    mark = { x: el.offsetLeft, y, w: el.offsetWidth, h, shown: true };
  }

  $effect(() => {
    void [active, tabs.length, underline, container];
    measure();
  });

  function onKeydown(event: KeyboardEvent): void {
    const step = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (step === 0) return;
    const index = tabs.findIndex((tab) => tab.id === active);
    const next = tabs[(index + step + tabs.length) % tabs.length];
    select(next.id);
  }
</script>

<div class="tabs" class:underline role="tablist" tabindex="-1" onkeydown={onKeydown} bind:this={container}>
  <span
    class="mark"
    class:shown={mark.shown}
    aria-hidden="true"
    style:transform="translate({mark.x}px, {mark.y}px)"
    style:width="{mark.w}px"
    style:height="{mark.h}px"
  ></span>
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
    position: relative;
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-2);
  }
  .mark {
    position: absolute;
    top: 0;
    left: 0;
    z-index: 0;
    border-radius: var(--r-pill);
    background: var(--brand-strong);
    opacity: 0;
    pointer-events: none;
    transition:
      transform var(--t-med) var(--ease-out),
      width var(--t-med) var(--ease-out),
      height var(--t-med) var(--ease-out),
      opacity var(--t-fast);
  }
  .mark.shown {
    opacity: 1;
  }
  .tab {
    position: relative;
    z-index: 1;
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
    background: none;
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
  .tabs.underline .mark {
    border-radius: 0;
    background: var(--brand);
  }
  .tabs.underline .tab.active {
    background: none;
    color: var(--brand-title);
    font-weight: 600;
  }
  .tab:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
