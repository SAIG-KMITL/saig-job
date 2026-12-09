<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import type { Snippet } from 'svelte';
  import type { IconComponent, MenuItem } from '$lib/types';
  import { EXIT_MS, glide } from './motion';

  interface Props {
    label: string;
    items: MenuItem[];
    align?: 'left' | 'right';
    up?: boolean;
    trigger: Snippet;
  }

  let { label, items, align = 'right', up = false, trigger }: Props = $props();
  let open = $state(false);
  let root = $state<HTMLDivElement | undefined>();

  function choose(item: MenuItem): void {
    open = false;
    item.onselect();
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') open = false;
  }

  function onWindowPointer(event: PointerEvent): void {
    if (open && root && !root.contains(event.target as Node)) open = false;
  }
</script>

<svelte:window onpointerdown={onWindowPointer} />

<div class="menu" bind:this={root} onkeydown={onKeydown} role="presentation">
  <button
    type="button"
    class="trigger"
    aria-haspopup="menu"
    aria-expanded={open}
    aria-label={label}
    onclick={() => (open = !open)}
  >
    {@render trigger()}
  </button>
  {#if open}
    <ul
      class="panel {align} {up ? 'up' : ''}"
      role="menu"
      in:glide={{ token: '--t-fast', scale: 0.97 }}
      out:glide={{ duration: EXIT_MS, scale: 0.97 }}
    >
      {#each items as item (item.label)}
        {#if item.dividerBefore}<li role="none"><hr class="divider" /></li>{/if}
        <li role="none">
          <button
            type="button"
            role="menuitem"
            class="item"
            class:danger={item.danger}
            class:accent={item.accent}
            onclick={() => choose(item)}
          >
            {#if item.icon}<Icon icon={item.icon} size={16} />{/if}
            <span class="label">{item.label}</span>
            {#if item.hint}<span class="hint">{item.hint}</span>{/if}
          </button>
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .menu {
    position: relative;
    display: inline-flex;
  }
  .trigger {
    display: inline-flex;
    border: 0;
    padding: 0;
    background: none;
    color: inherit;
    border-radius: var(--r-input);
  }
  .trigger:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .panel {
    position: absolute;
    top: calc(100% + 4px);
    z-index: 60;
    min-width: 200px;
    margin: 0;
    padding: var(--sp-1);
    list-style: none;
    background: var(--panel);
    border: 1.5px solid var(--line-grey);
    border-radius: var(--r-input);
    box-shadow: 0 8px 32px oklch(20% 0.1 265 / 0.12);
    transform-origin: top;
  }
  .panel.up {
    transform-origin: bottom;
  }
  .panel.left {
    left: 0;
  }
  .panel.right {
    right: 0;
  }
  .panel.up {
    top: auto;
    bottom: calc(100% + 4px);
  }
  .divider {
    margin: var(--sp-1) 0;
    border: 0;
    border-top: 1px solid var(--line-grey);
  }
  .item {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    height: 36px;
    padding: 0 var(--sp-3);
    border: 0;
    border-radius: var(--r-item);
    background: none;
    color: var(--text);
    text-align: left;
    transition: background-color var(--t-fast);
  }
  .item:hover,
  .item:focus-visible {
    background: var(--brand-wash);
    outline: none;
  }
  .item.danger {
    color: var(--bad);
  }
  .item.accent :global(svg) {
    color: var(--ok);
  }
  .label {
    flex: 1;
  }
  .hint {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
</style>
