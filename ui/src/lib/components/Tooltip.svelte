<script lang="ts">
  import type { Snippet } from 'svelte';

  type Side = 'bottom' | 'right';

  let { text, side = 'bottom', children }: { text: string; side?: Side; children: Snippet } = $props();
</script>

<span class="tip {side}" data-tip={text}>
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
    padding: 3px 8px;
    white-space: nowrap;
    font-size: var(--fs-sm);
    color: var(--text);
    background: var(--panel);
    border: 1px solid var(--line-grey);
    border-radius: var(--r-item);
    box-shadow: 0 8px 24px rgb(0 0 0 / 0.08);
    opacity: 0;
    pointer-events: none;
    z-index: 50;
    transition: opacity var(--t-fast);
  }
  .tip.bottom::after {
    top: calc(100% + 6px);
    left: 50%;
    transform: translateX(-50%);
  }
  .tip.right::after {
    top: 50%;
    left: calc(100% + 10px);
    transform: translateY(-50%);
  }
  .tip:hover::after,
  .tip:focus-within::after {
    opacity: 1;
  }
</style>
