<script lang="ts">
  import type { Snippet } from 'svelte';
  import Card from './Card.svelte';

  interface Props {
    label: string;
    value: string;
    children?: Snippet;
  }

  let { label, value, children }: Props = $props();
</script>

<Card padded={false}>
  <div class="stat">
    <div class="label">{label}</div>
    <div class="value">{value}</div>
    {#if children}{@render children()}{/if}
  </div>
</Card>

<style>
  .stat {
    display: grid;
    gap: var(--sp-2);
    padding: var(--sp-4);
  }
  .label {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .value {
    font-size: var(--fs-2xl);
    font-weight: 600;
    font-variant-numeric: tabular-nums;
  }
</style>
