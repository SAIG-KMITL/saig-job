<script lang="ts">
  import type { Crumb } from '$lib/api/types';

  let { items }: { items: Crumb[] } = $props();
</script>

<nav class="crumbs" aria-label="Breadcrumb">
  {#each items as item, i (i)}
    {#if i > 0}<span class="sep" aria-hidden="true">/</span>{/if}
    {#if item.href && i < items.length - 1}
      <a class="seg" href={item.href}>{item.label}</a>
    {:else}
      <span class="seg current" aria-current={i === items.length - 1 ? 'page' : undefined}>{item.label}</span>
    {/if}
  {/each}
</nav>

<style>
  .crumbs {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .seg {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: inherit;
    text-decoration: none;
  }
  a.seg:hover {
    color: var(--text);
  }
  .current {
    color: var(--text);
  }
  .sep {
    color: var(--text-muted);
  }
</style>
