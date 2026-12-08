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
    background: var(--bg);
    border: 1px solid var(--line);
  }
  .padded {
    padding: var(--sp-5);
  }
</style>
