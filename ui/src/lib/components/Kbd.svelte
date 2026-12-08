<script lang="ts">
  import type { Snippet } from 'svelte';

  let { children }: { children: Snippet } = $props();
</script>

<kbd class="kbd">{@render children()}</kbd>

<style>
  .kbd {
    display: inline-block;
    min-width: 20px;
    padding: 1px 6px;
    text-align: center;
    font-size: var(--fs-sm);
    color: var(--text-muted);
    background: var(--bg-alt);
    border: 1px solid var(--line);
    border-bottom-width: 2px;
    border-radius: var(--r-sm);
  }
</style>
