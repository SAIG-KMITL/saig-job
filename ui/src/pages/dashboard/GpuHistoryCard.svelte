<script lang="ts">
  import { onMount } from 'svelte';
  import { api } from '$lib/api/api';
  import AreaChart from '$lib/components/AreaChart.svelte';
  import Card from '$lib/components/Card.svelte';
  import { HISTORY_TICK_S, historyRange } from './dashboard';
  import { formatClock, formatGb, nowSeconds } from '$lib/utils/format';
  import { createPoller, HISTORY_POLL_MS } from '$lib/api/poll';
  import type { ChartPoint, Range } from '$lib/utils/chart';
  import type { GpuHistoryReply } from '$lib/api/types';

  interface Props {
    total: number;
  }

  let { total }: Props = $props();

  let points = $state<ChartPoint[]>([]);
  let range = $state<Range>(historyRange(nowSeconds()));

  async function refresh(): Promise<void> {
    const nowS = nowSeconds();
    const since = Math.floor(historyRange(nowS).min);
    const reply = await api<GpuHistoryReply>('GET', `/gpu/history?since=${since}`).catch(() => null);
    if (!reply) return;
    range = historyRange(nowS);
    points = reply.points.map((point) => ({ t: point.t, value: point.used_gb }));
  }

  onMount(() => {
    const poller = createPoller(refresh, HISTORY_POLL_MS);
    poller.start();
    return () => poller.stop();
  });
</script>

<Card padded={false}>
  <div class="card-body">
    <h2 class="title">GPU memory, last hour</h2>
    <AreaChart
      {points}
      max={total}
      from={range.min}
      to={range.max}
      tickStep={HISTORY_TICK_S}
      formatY={formatGb}
      formatX={formatClock}
      label="GPU memory used over the last hour"
    />
  </div>
</Card>

<style>
  .card-body {
    display: grid;
    gap: var(--sp-3);
    padding: var(--sp-4);
  }
  .title {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-md);
    font-weight: 600;
    color: var(--brand-title);
  }
</style>
