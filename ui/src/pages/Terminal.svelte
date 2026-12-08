<script lang="ts">
  import type { PageProps } from '$lib/types';

  import EmptyState from '$lib/components/EmptyState.svelte';

  let props: PageProps = $props();
</script>

<h1 class="title">Terminal</h1>
<EmptyState title="Terminal" text="Shell on this server. Coming soon." />

<style>
  .title { font-size: var(--fs-2xl); margin-bottom: var(--sp-4); }
</style>
