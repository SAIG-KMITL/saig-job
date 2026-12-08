<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    label: string;
    id?: string;
    hint?: string;
    error?: string;
    children: Snippet;
  }

  let { label, id, hint, error, children }: Props = $props();
</script>

<div class="field">
  <label class="label" for={id}>{label}</label>
  {@render children()}
  {#if error}
    <p class="msg error" role="alert">{error}</p>
  {:else if hint}
    <p class="msg">{hint}</p>
  {/if}
</div>

<style>
  .field {
    display: grid;
    gap: var(--sp-1);
  }
  .label {
    font-size: var(--fs-sm);
    font-weight: 600;
    color: var(--text);
  }
  .msg {
    margin: 0;
    font-size: var(--fs-xs);
    color: var(--text-muted);
  }
  .error {
    color: var(--danger);
  }
</style>
