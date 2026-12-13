<script lang="ts">
  import type { Snippet } from 'svelte';
  import X from '~icons/material-symbols/close';
  import IconButton from './IconButton.svelte';
  import { glide } from './motion';

  const FOCUSABLE =
    'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';

  interface Props {
    open?: boolean;
    title: string;
    onclose?: () => void;
    children: Snippet;
    footer?: Snippet;
  }

  let { open = $bindable(false), title, onclose, children, footer }: Props = $props();
  let dialog = $state<HTMLDivElement | undefined>();

  function close(): void {
    open = false;
    onclose?.();
  }

  function focusables(): HTMLElement[] {
    return dialog ? [...dialog.querySelectorAll<HTMLElement>(FOCUSABLE)] : [];
  }

  function trapTab(event: KeyboardEvent): void {
    const items = focusables();
    if (items.length === 0) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') {
      event.stopPropagation();
      close();
    } else if (event.key === 'Tab') {
      trapTab(event);
    }
  }

  $effect(() => {
    if (!open) return;
    const returnTo = document.activeElement as HTMLElement | null;
    focusables()[0]?.focus();
    return () => returnTo?.focus();
  });
</script>

{#if open}
  <div class="backdrop" role="presentation" onclick={close} transition:glide>
    <div
      class="dialog"
      in:glide={{ token: '--t-med', y: 8, scale: 0.98 }}
      role="dialog"
      aria-modal="true"
      aria-label={title}
      tabindex="-1"
      bind:this={dialog}
      onclick={(event) => event.stopPropagation()}
      onkeydown={onKeydown}
    >
      <header class="head">
        <h2 class="title">{title}</h2>
        <IconButton label="Close" icon={X} onclick={close} />
      </header>
      <div class="body">{@render children()}</div>
      {#if footer}<footer class="foot">{@render footer()}</footer>{/if}
    </div>
  </div>
{/if}

<style>
  .backdrop {
    position: fixed;
    inset: 0;
    z-index: 100;
    display: grid;
    place-items: center;
    padding: var(--sp-4);
    background: color-mix(in srgb, var(--text) 45%, transparent);
  }
  .dialog {
    width: min(480px, 100%);
    max-height: calc(100vh - 2 * var(--sp-4));
    display: flex;
    flex-direction: column;
    background: var(--panel);
    border: 1.5px solid var(--brand-line);
    border-radius: var(--r-panel);
    box-shadow: 0 8px 32px oklch(20% 0.1 265 / 0.12);
  }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: var(--sp-5) var(--sp-5) 0;
  }
  .title {
    font-size: var(--fs-lg);
    font-weight: 600;
    color: var(--brand-title);
  }
  .body {
    padding: var(--sp-4) var(--sp-5) var(--sp-5);
    overflow: auto;
  }
  .foot {
    display: flex;
    justify-content: flex-end;
    gap: var(--sp-2);
    padding: 0 var(--sp-5) var(--sp-5);
  }
</style>
