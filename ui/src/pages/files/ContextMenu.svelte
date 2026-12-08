<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import type { MenuItem } from '$lib/types';

  // ============================
  // Config
  // ============================
  const MENU_WIDTH_PX = 220;
  const EDGE_PX = 8;

  // ============================
  // Types
  // ============================
  interface Props {
    x: number;
    y: number;
    items: MenuItem[];
    onclose: () => void;
  }

  // ============================
  // State
  // ============================
  let { x, y, items, onclose }: Props = $props();

  // ============================
  // Helpers
  // ============================
  const left = $derived(Math.max(EDGE_PX, Math.min(x, window.innerWidth - MENU_WIDTH_PX - EDGE_PX)));

  function choose(item: MenuItem): void {
    onclose();
    item.onselect();
  }

  function onWindowPointer(event: PointerEvent): void {
    const target = event.target as Element | null;
    if (!target?.closest('.context-menu')) onclose();
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') onclose();
  }
</script>

<svelte:window onpointerdown={onWindowPointer} onkeydown={onKeydown} onresize={onclose} />

<ul class="context-menu" role="menu" style:left="{left}px" style:top="{y}px">
  {#each items as item (item.label)}
    <li role="none">
      <button type="button" role="menuitem" class="item" class:danger={item.danger} onclick={() => choose(item)}>
        {#if item.icon}<Icon icon={item.icon} size={16} />{/if}
        <span class="label">{item.label}</span>
        {#if item.hint}<span class="hint">{item.hint}</span>{/if}
      </button>
    </li>
  {/each}
</ul>

<style>
  .context-menu {
    position: fixed;
    z-index: 70;
    min-width: 200px;
    margin: 0;
    padding: var(--sp-1);
    list-style: none;
    background: var(--panel);
    border: 1px solid var(--line-grey);
    border-radius: var(--r-input);
    box-shadow: 0 8px 24px rgb(0 0 0 / 0.08);
  }
  .item {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    width: 100%;
    padding: 0 var(--sp-3);
    min-height: 32px;
    border: 0;
    border-radius: var(--r-item);
    background: none;
    color: var(--text);
    font: inherit;
    font-size: var(--fs-sm);
    text-align: left;
  }
  .item:hover,
  .item:focus-visible {
    background: var(--brand-wash);
    outline: none;
  }
  .item.danger {
    color: var(--bad);
  }
  .label {
    flex: 1;
  }
  .hint {
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
</style>
