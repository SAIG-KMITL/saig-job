<script lang="ts">
  import Meter from '$lib/components/Meter.svelte';
  import StatCard from '$lib/components/StatCard.svelte';
  import { gpuUsage } from '$lib/utils/gpu';
  import { EMPTY_VALUE, formatGb } from '$lib/utils/format';

  import type { GpuReply } from '$lib/api/types';

  interface Props {
    gpu: GpuReply | null;
    daemonOk: boolean | null;
  }

  let { gpu, daemonOk }: Props = $props();

  const usage = $derived(gpu ? gpuUsage(gpu) : { used: 0, total: 0 });
  const daemonValue = $derived(daemonOk === null ? EMPTY_VALUE : daemonOk ? 'Reachable' : 'Unreachable');
</script>

<div class="stats">
  <StatCard label="Daemon" value={daemonValue} />
  <StatCard label="GPU in use" value={gpu ? `${usage.used.toFixed(1)} / ${formatGb(usage.total)}` : EMPTY_VALUE}>
    {#if gpu}<Meter value={usage.used} max={usage.total} />{/if}
  </StatCard>
  <StatCard label="Reserve" value={gpu ? formatGb(gpu.reserve_gb) : EMPTY_VALUE} />
  <StatCard label="Running / queued" value={gpu ? `${gpu.running} / ${gpu.queued}` : EMPTY_VALUE} />
</div>

<style>
  .stats {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--sp-4);
  }
  @media (max-width: 1099px) {
    .stats {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
  }
  @media (max-width: 767px) {
    .stats {
      grid-template-columns: 1fr;
    }
  }
</style>
