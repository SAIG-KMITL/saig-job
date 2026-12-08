<script lang="ts">
  import X from '~icons/material-symbols/close';
  import { dismissToast, toasts } from '$lib/stores/toasts.svelte';
  import IconButton from './IconButton.svelte';
  import { glide } from './motion';
</script>

<div class="stack" role="status" aria-live="polite">
  {#each toasts.items as item (item.id)}
    <div class="toast {item.kind}" in:glide={{ token: '--t-med', x: 16 }} out:glide={{ token: '--t-med' }}>
      <span class="text">{item.text}</span>
      <IconButton label="Dismiss" icon={X} size={14} onclick={() => dismissToast(item.id)} />
    </div>
  {/each}
</div>

<style>
  .stack {
    position: fixed;
    right: var(--sp-4);
    bottom: var(--sp-4);
    z-index: 200;
    display: grid;
    gap: var(--sp-2);
    width: min(360px, calc(100vw - 2 * var(--sp-4)));
  }
  .toast {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    padding: var(--sp-3) var(--sp-3) var(--sp-3) var(--sp-4);
    background: var(--panel);
    border: 1.5px solid var(--brand-line);
    border-left: 3px solid var(--brand);
    border-radius: var(--r-input);
    font-size: var(--fs-sm);
  }
  .toast.ok {
    border-left-color: var(--ok);
  }
  .toast.warn {
    border-left-color: var(--warn);
  }
  .toast.danger {
    border-left-color: var(--bad);
  }
  .text {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
  }
</style>
