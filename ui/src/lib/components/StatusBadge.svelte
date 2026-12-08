<script lang="ts">
  import type { JobStatus } from '$lib/types';
  import { statusTone } from '$lib/status';

  let { status }: { status: JobStatus } = $props();
  const tone = $derived(statusTone(status));
</script>

<span class="badge {tone}">■ {status}</span>

<style>
  .badge {
    white-space: nowrap;
    font-size: var(--fs-sm);
  }
  .queued,
  .idle {
    color: var(--wait);
  }
  .info {
    color: var(--run);
  }
  .ok {
    color: var(--ok);
  }
  .danger {
    color: var(--bad);
  }
  .warn {
    color: var(--warn);
  }
</style>
