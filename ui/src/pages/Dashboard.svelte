<script lang="ts">
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  import { gpuUsage } from '$lib/gpu';
  import { createPoller, LIVE_POLL_MS } from '$lib/poll';
  import { EMPTY_VALUE, formatGb } from '$lib/format';
  import { navigate } from '$lib/stores/route.svelte';
  import type { GpuReply, JobSummary, JobsReply, LimitsReply, PageProps } from '$lib/types';
  import Meter from '$lib/components/Meter.svelte';
  import Card from '$lib/components/Card.svelte';
  import GpuHistoryCard from './dashboard/GpuHistoryCard.svelte';
  import LimitsCard from './dashboard/LimitsCard.svelte';
  import RecentJobsCard from './dashboard/RecentJobsCard.svelte';
  import { recentJobs, runningVram } from './dashboard/dashboard';

  let props: PageProps = $props();

  let gpu = $state<GpuReply | null>(null);
  let limits = $state<LimitsReply | null>(null);
  let myJobs = $state<JobSummary[]>([]);

  const usage = $derived(gpu ? gpuUsage(gpu) : { used: 0, total: 0 });
  const gpuValue = $derived(gpu ? `${usage.used.toFixed(1)} / ${formatGb(usage.total)}` : EMPTY_VALUE);
  const runningValue = $derived(limits ? String(limits.used.running) : EMPTY_VALUE);
  const queuedValue = $derived(limits ? String(limits.used.queued) : EMPTY_VALUE);
  const summaryGpu = $derived(gpu ? `${usage.used.toFixed(1)} of ${formatGb(usage.total)}` : EMPTY_VALUE);
  const vramUsed = $derived(runningVram(myJobs));
  const recent = $derived(recentJobs(myJobs));

  async function refresh(): Promise<void> {
    const [nextGpu, nextLimits, nextJobs] = await Promise.all([
      api<GpuReply>('GET', '/gpu').catch(() => null),
      api<LimitsReply>('GET', '/limits').catch(() => null),
      api<JobsReply>('GET', '/jobs').catch(() => null),
    ]);
    if (nextGpu) gpu = nextGpu;
    if (nextLimits) limits = nextLimits;
    if (nextJobs) myJobs = nextJobs.jobs;
  }

  onMount(() => {
    const poller = createPoller(refresh, LIVE_POLL_MS);
    poller.start();
    return () => poller.stop();
  });
</script>

<section class="summary" aria-label="Summary">
  <span>GPU: {summaryGpu} in use</span>
  <span>{runningValue} running</span>
  <span>{queuedValue} waiting</span>
</section>

<div class="boxes">
  <Card>
    <h2 class="label">GPU memory</h2>
    <p class="big">{gpuValue}</p>
    {#if gpu}<Meter value={usage.used} max={usage.total} />{/if}
  </Card>
  <Card>
    <h2 class="label">Your jobs</h2>
    <div class="counts">
      <p class="big">{runningValue}</p>
      <span class="note">running</span>
      <p class="big">{queuedValue}</p>
      <span class="note">waiting</span>
    </div>
  </Card>
  <LimitsCard reply={limits} {vramUsed} />
</div>

<GpuHistoryCard total={usage.total} />

<RecentJobsCard jobs={recent} />

<style>
  .summary {
    display: flex;
    flex-wrap: wrap;
    gap: var(--sp-5);
    margin-bottom: var(--sp-5);
    font-size: var(--fs-md);
  }
  .boxes {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: var(--sp-4);
    margin-bottom: var(--sp-5);
  }
  .label {
    margin: 0 0 var(--sp-2);
    font-size: var(--fs-md);
    font-weight: 600;
    color: var(--brand-title);
  }
  .big {
    margin: 0 0 var(--sp-3);
    font-size: 28px;
    font-weight: 600;
    color: var(--brand-title);
  }
  .counts {
    display: grid;
    grid-template-columns: auto auto;
    align-items: baseline;
    justify-content: start;
    gap: 0 var(--sp-2);
  }
  .counts .big {
    margin: 0;
  }
  .note {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  :global(.boxes > *),
  :global(.recent) {
    margin-bottom: 0;
  }
  @media (max-width: 1099px) {
    .boxes {
      grid-template-columns: 1fr;
    }
  }
</style>
