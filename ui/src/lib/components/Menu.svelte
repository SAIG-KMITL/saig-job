<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import type { Snippet } from 'svelte';
  import type { IconComponent, MenuItem } from '$lib/types';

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
  <button class="trigger" aria-haspopup="menu" aria-expanded={open} aria-label={label} onclick={() => (open = !open)}>
    {@render trigger()}
  </button>
  {#if open}
    <ul class="panel {align} {up ? 'up' : ''}" role="menu">
      {#each items as item (item.label)}
        <li role="none">
          <button role="menuitem" class="item" class:danger={item.danger} onclick={() => choose(item)}>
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
    border-radius: var(--r-md);
  }
  .trigger:focus-visible {
    box-shadow: var(--focus);
  }
  .panel {
    position: absolute;
    top: calc(100% + 6px);
    z-index: 60;
    min-width: 200px;
    margin: 0;
    padding: var(--sp-1);
    list-style: none;
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: var(--r-md);
    box-shadow: var(--shadow);
  }
  .panel.left {
    left: 0;
  }
  .panel.right {
    right: 0;
  }
  .panel.up {
    top: auto;
    bottom: calc(100% + 6px);
  }
  .item {
    display: flex;
    align-items: center;
    gap: 10px;
    width: 100%;
    height: 34px;
    padding: 0 var(--sp-3);
    border: 0;
    border-radius: var(--r-sm);
    background: none;
    color: var(--text);
    text-align: left;
  }
  .item:hover,
  .item:focus-visible {
    background: var(--surface-3);
    outline: none;
  }
  .item.danger {
    color: var(--danger);
  }
  .label {
    flex: 1;
  }
  .hint {
    font-size: var(--fs-xs);
    color: var(--text-faint);
  }
</style>
