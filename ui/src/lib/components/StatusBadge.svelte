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
    font-size: var(--fs-xs);
    font-weight: 600;
    white-space: nowrap;
  }
  .queued {
    color: var(--queued);
    background: var(--queued-soft);
  }
  .info {
    color: var(--info);
    background: var(--accent-soft);
  }
  .ok {
    color: var(--ok);
    background: var(--ok-soft);
  }
  .danger {
    color: var(--danger);
    background: var(--danger-soft);
  }
  .idle {
    color: var(--idle);
    background: var(--surface-3);
  }
  .warn {
    color: var(--warn);
    background: var(--warn-soft);
  }
  .dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: currentColor;
    animation: pulse 1.4s ease-in-out infinite;
  }
  @keyframes pulse {
    50% {
      opacity: 0.3;
    }
  }
</style>
