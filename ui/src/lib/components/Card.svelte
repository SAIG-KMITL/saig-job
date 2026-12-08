<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    padded?: boolean;
    children: Snippet;
  }

  let { padded = true, children }: Props = $props();
</script>

<section class="card" class:padded>
  {@render children()}
</section>

<style>
  .card {
    background: var(--panel);
    border: 1.5px solid var(--brand-line);
    border-radius: var(--r-panel);
  }
  .padded {
    padding: var(--sp-5);
  }
</style>
