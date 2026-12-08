<script lang="ts">
  import type { PageProps } from '$lib/types';

  import EmptyState from '$lib/components/EmptyState.svelte';

  let props: PageProps = $props();
</script>

<h1 class="title">Jobs</h1>
<EmptyState title="Jobs" text="Your jobs and their logs. Coming soon." />

<style>
  .title { font-size: var(--fs-2xl); margin-bottom: var(--sp-4); }
</style>
