<script lang="ts">
  import type { JobStatus } from '$lib/types';
  import { isPulsing, statusTone } from '$lib/status';

  let { status }: { status: JobStatus } = $props();
  const tone = $derived(statusTone(status));
</script>

<span class="badge {tone}">
  {#if isPulsing(status)}<span class="dot" aria-hidden="true"></span>{/if}
  {status}
</span>

<style>
  .badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: var(--fs-sm);
    font-weight: 600;
    white-space: nowrap;
  }
  .queued {
    color: var(--wait);
    background: var(--bg-alt);
  }
  .info {
    color: var(--accent);
    background: var(--bg-alt);
  }
  .ok {
    color: var(--ok);
    background: var(--bg-alt);
  }
  .danger {
    color: var(--bad);
    background: var(--bg-alt);
  }
  .idle {
    color: var(--wait);
    background: var(--bg-alt);
  }
  .warn {
    color: var(--warn);
    background: var(--bg-alt);
  }
  .dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
  }
</style>
