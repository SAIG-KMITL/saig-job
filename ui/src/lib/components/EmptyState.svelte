<script lang="ts">
  import type { Snippet } from 'svelte';
  import type { IconComponent } from '$lib/types';
  import Icon from './Icon.svelte';

  interface Props {
    icon?: IconComponent;
    title: string;
    text?: string;
    action?: Snippet;
  }

  let { icon, title, text, action }: Props = $props();
</script>

<div class="empty">
  {#if icon}<Icon {icon} size={28} class="icon" />{/if}
  <h3 class="title">{title}</h3>
  {#if text}<p class="text">{text}</p>{/if}
  {#if action}<div class="action">{@render action()}</div>{/if}
</div>

<style>
  .empty {
    display: grid;
    justify-items: center;
    gap: var(--sp-2);
    padding: var(--sp-5) var(--sp-4);
    text-align: center;
  }
  .empty :global(.icon) {
    color: var(--text-muted);
  }
  .title {
    font-size: var(--fs-lg);
  }
  .text {
    margin: 0;
    max-width: 48ch;
    color: var(--text-muted);
  }
  .action {
    margin-top: var(--sp-2);
  }
</style>
