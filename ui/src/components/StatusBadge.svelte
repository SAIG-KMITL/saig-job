<script lang="ts">
  import type { JobStatus } from '$lib/api/types';
  import { statusTone } from '$lib/utils/status';

  let { status }: { status: JobStatus } = $props();
  const tone = $derived(statusTone(status));
</script>

<span class="badge {tone}">{status}</span>

<style>
  .badge {
    display: inline-flex;
    align-items: center;
    height: 24px;
    padding: 0 10px;
    border: 1.5px solid currentColor;
    border-radius: var(--r-pill);
    font-size: var(--fs-sm);
    font-weight: 500;
    white-space: nowrap;
  }
  .queued {
    color: var(--text-muted);
  }
  .info {
    color: var(--brand);
  }
  .ok {
    color: var(--ok);
  }
  .danger {
    color: var(--bad-text);
  }
  .idle {
    color: var(--text-caption);
  }
  .warn {
    color: var(--warn);
  }
</style>
