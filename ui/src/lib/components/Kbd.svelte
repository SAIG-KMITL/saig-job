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
    font-size: 12px;
    font-family: var(--mono);
    color: var(--text-muted);
    background: var(--panel);
    border: 1px solid var(--brand-line);
    border-radius: 6px;
  }
</style>
