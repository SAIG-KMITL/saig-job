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
    font-size: var(--fs-sm);
    color: var(--text);
    background: var(--brand-wash);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-item);
    box-shadow: 0 8px 32px oklch(20% 0.1 265 / 0.12);
    opacity: 0;
    pointer-events: none;
    z-index: 50;
  }
  .tip:hover::after,
  .tip:focus-within::after {
    opacity: 1;
  }
</style>
