<script lang="ts">
  import type { Snippet } from 'svelte';

  interface Props {
    padded?: boolean;
    elevated?: boolean;
    children: Snippet;
  }

  let { padded = true, elevated = false, children }: Props = $props();
</script>

<section class="card" class:padded class:elevated>
  {@render children()}
</section>

<style>
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--r-lg);
  }
  .padded {
    padding: var(--sp-5);
  }
  .elevated {
    box-shadow: var(--shadow);
  }
</style>
