<script lang="ts">
  import type { Snippet } from 'svelte';

  let { text, children }: { text: string; children: Snippet } = $props();
</script>

<span class="tip" data-tip={text}>
  {@render children()}
</span>

<style>
  .tip {
    position: relative;
    display: inline-flex;
  }
  .tip::after {
    content: attr(data-tip);
    position: absolute;
    top: calc(100% + 6px);
    left: 50%;
    transform: translateX(-50%);
    padding: 3px 8px;
    white-space: nowrap;
    font-size: var(--fs-xs);
    color: var(--text);
    background: var(--surface-3);
    border: 1px solid var(--border);
    border-radius: var(--r-sm);
    box-shadow: var(--shadow);
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--dur) var(--ease);
    z-index: 50;
  }
  .tip:hover::after,
  .tip:focus-within::after {
    opacity: 1;
  }
</style>
