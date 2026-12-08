<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    title: string;
    text?: string;
    action?: Snippet;
  }

  let { title, text, action }: Props = $props();
</script>

<div class="empty">
  <h3 class="title">{title}</h3>
  {#if text}<p class="text">{text}</p>{/if}
  {#if action}<div class="action">{@render action()}</div>{/if}
</div>

<style>
  .empty {
    display: grid;
    justify-items: start;
    gap: var(--sp-2);
    padding: var(--sp-4) 0;
  }
  .title {
    font-size: var(--fs-md);
    font-weight: 600;
  }
  .text {
    margin: 0;
    max-width: 60ch;
    color: var(--text-muted);
  }
  .action {
    margin-top: var(--sp-1);
  }
</style>
