<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger';
    size?: 'sm' | 'md';
    loading?: boolean;
    full?: boolean;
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
    type = 'button',
    disabled = false,
    onclick,
    children,
  }: Props = $props();
</script>

<button
  class="btn {variant} {size}"
  class:full
  class:loading
  {type}
  disabled={disabled || loading}
  aria-busy={loading}
  {onclick}
>
  {#if loading}<span class="spinner" aria-hidden="true"></span>{/if}
  {@render children?.()}
</button>

<style>
  .btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: var(--sp-2);
    border: 1px solid transparent;
    border-radius: var(--r-md);
    white-space: nowrap;
    font-weight: 600;
  }
  .sm {
    height: 28px;
    padding: 0 var(--sp-3);
    font-size: var(--fs-sm);
  }
  .md {
    height: 34px;
    padding: 0 var(--sp-4);
    font-size: var(--fs-md);
  }
  .full {
    width: 100%;
  }
  .primary {
    background: var(--accent);
    color: var(--accent-fg);
  }
  .primary:hover:not(:disabled) {
    background: var(--accent);
  }
  .secondary {
    background: var(--bg-alt);
    border-color: var(--line);
    color: var(--text);
  }
  .secondary:hover:not(:disabled) {
    border-color: var(--line);
    background: var(--bg-alt);
  }
  .ghost {
    background: transparent;
    color: var(--text-muted);
  }
  .ghost:hover:not(:disabled) {
    background: var(--bg-alt);
    color: var(--text);
  }
  .danger {
    background: var(--bad);
    color: #fff;
  }
  .danger:hover:not(:disabled) {
    filter: brightness(1.08);
  }
  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .btn:focus-visible {
    box-shadow: var(--focus);
  }
  .spinner {
    width: 14px;
    height: 14px;
    border-radius: 50%;
    border: 2px solid currentColor;
    border-right-color: transparent;
  }
</style>
