<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
    size?: 'sm' | 'md';
    loading?: boolean;
    full?: boolean;
    filled?: boolean;
    type?: 'button' | 'submit';
    disabled?: boolean;
    onclick?: (event: MouseEvent) => void;
    children?: Snippet;
  }

  let {
    variant = 'secondary',
    size = 'md',
    loading = false,
    full = false,
    filled = false,
    type = 'button',
    disabled = false,
    onclick,
    children,
  }: Props = $props();
</script>

<button
  class="btn {variant} {size}"
  class:full
  class:filled
  class:loading
  {type}
  disabled={disabled || loading}
  aria-busy={loading}
  {onclick}
>
  {@render children?.()}
</button>

<style>
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--sp-2);
    border: 1px solid var(--line);
    border-radius: var(--r-md);
    background: var(--bg);
    color: var(--text);
    white-space: nowrap;
    font-weight: 400;
  }
  .sm {
    height: 26px;
    padding: 0 var(--sp-3);
    font-size: var(--fs-sm);
  }
  .md {
    height: 30px;
    padding: 0 var(--sp-3);
    font-size: var(--fs-md);
  }
  .full {
    width: 100%;
  }
  .primary {
    border-color: var(--accent);
    background: var(--accent);
    color: var(--accent-fg);
  }
  .secondary:hover:not(:disabled) {
    background: var(--bg-alt);
  }
  .ghost {
    border-color: transparent;
    background: transparent;
    color: var(--text);
  }
  .ghost:hover:not(:disabled) {
    background: var(--bg-alt);
  }
  .danger {
    color: var(--bad);
  }
  .danger.filled {
    border-color: var(--bad);
    background: var(--bad);
    color: var(--accent-fg);
  }
  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .btn:focus-visible {
    box-shadow: var(--focus);
  }
</style>
