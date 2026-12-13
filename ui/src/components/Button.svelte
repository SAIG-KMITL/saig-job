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
    border: 1.5px solid transparent;
    border-radius: var(--r-pill);
    white-space: nowrap;
    font-weight: 500;
    font-size: var(--fs-md);
    padding: 0 var(--sp-5);
    transition:
      background-color var(--t-fast),
      border-color var(--t-fast),
      color var(--t-fast),
      transform var(--t-fast);
  }
  .btn:active:not(:disabled) {
    transform: scale(0.97);
  }
  .sm {
    height: 32px;
    padding: 0 var(--sp-4);
    font-size: var(--fs-sm);
  }
  .md {
    height: 40px;
  }
  .full {
    width: 100%;
  }
  .primary {
    border-color: var(--brand-strong);
    background: var(--brand-strong);
    color: var(--accent-fg);
  }
  .secondary {
    border-color: var(--brand-strong);
    background: var(--panel);
    color: var(--brand-body);
  }
  .secondary:hover:not(:disabled) {
    background: var(--brand-wash);
  }
  :global([data-theme='dark']) .secondary {
    border-color: var(--brand-line);
    color: var(--text-muted);
  }
  .ghost {
    background: transparent;
    color: var(--brand-body);
  }
  .ghost:hover:not(:disabled) {
    background: var(--brand-wash);
  }
  .danger {
    border-color: var(--bad);
    background: var(--panel);
    color: var(--bad-text);
  }
  .danger.filled {
    background: var(--bad);
    color: var(--accent-fg);
  }
  .btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .btn:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
