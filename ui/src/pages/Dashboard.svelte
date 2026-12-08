<script lang="ts">
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  import { gpuUsage } from '$lib/gpu';
  import { createPoller, LIVE_POLL_MS } from '$lib/poll';
  import { EMPTY_VALUE, formatGb } from '$lib/format';
  import { navigate } from '$lib/stores/route.svelte';
  import type { GpuReply, JobSummary, JobsReply, LimitsReply, PageProps } from '$lib/types';
  import Meter from '$lib/components/Meter.svelte';
  import StatCard from '$lib/components/StatCard.svelte';
  import GpuHistoryCard from './dashboard/GpuHistoryCard.svelte';
  import LimitsCard from './dashboard/LimitsCard.svelte';
  import RecentJobsCard from './dashboard/RecentJobsCard.svelte';
  import { recentJobs, runningVram } from './dashboard/dashboard';

  let props: PageProps = $props();

  let gpu = $state<GpuReply | null>(null);
  let queue = $state<JobSummary[] | null>(null);
  let limits = $state<LimitsReply | null>(null);
  let myJobs = $state<JobSummary[]>([]);

  const usage = $derived(gpu ? gpuUsage(gpu) : { used: 0, total: 0 });
  const gpuValue = $derived(gpu ? `${usage.used.toFixed(1)} / ${formatGb(usage.total)}` : EMPTY_VALUE);
  const runningValue = $derived(limits ? String(limits.used.running) : EMPTY_VALUE);
  const queuedValue = $derived(limits ? String(limits.used.queued) : EMPTY_VALUE);
  const queueTotal = $derived(queue ? String(queue.length) : EMPTY_VALUE);
  const vramUsed = $derived(runningVram(myJobs));
  const recent = $derived(recentJobs(myJobs));

  async function refresh(): Promise<void> {
    const [nextGpu, nextQueue, nextLimits, nextJobs] = await Promise.all([
      api<GpuReply>('GET', '/gpu').catch(() => null),
      api<JobsReply>('GET', '/queue').catch(() => null),
      api<LimitsReply>('GET', '/limits').catch(() => null),
      api<JobsReply>('GET', '/jobs').catch(() => null),
    ]);
    if (nextGpu) gpu = nextGpu;
    if (nextQueue) queue = nextQueue.jobs;
    if (nextLimits) limits = nextLimits;
    if (nextJobs) myJobs = nextJobs.jobs;
  }

  onMount(() => {
    const poller = createPoller(refresh, LIVE_POLL_MS);
    poller.start();
    return () => poller.stop();
  });
</script>

<h1 class="title">Dashboard</h1>

<div class="stats">
  <StatCard label="GPU in use" value={gpuValue}>
    {#if gpu}<Meter value={usage.used} max={usage.total} />{/if}
  </StatCard>
  <StatCard label="My running" value={runningValue} />
  <StatCard label="My queued" value={queuedValue}>
    {#if limits}<span class="note">of {limits.limits.max_queued}</span>{/if}
  </StatCard>
  <StatCard label="Queue total" value={queueTotal} />
</div>

<div class="split">
  <GpuHistoryCard total={usage.total} />
  <LimitsCard reply={limits} {vramUsed} />
</div>

<RecentJobsCard jobs={recent} />

<style>
  .title {
    font-size: var(--fs-2xl);
    margin-bottom: var(--sp-4);
  }
  .stats {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: var(--sp-4);
    margin-bottom: var(--sp-4);
  }
  .split {
    display: grid;
    grid-template-columns: 2fr 1fr;
    gap: var(--sp-4);
    margin-bottom: var(--sp-4);
    align-items: start;
  }
  .note {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  @media (max-width: 1099px) {
    .stats {
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }
    .split {
      grid-template-columns: 1fr;
    }
  }
  @media (max-width: 767px) {
    .stats {
      grid-template-columns: 1fr;
    }
  }
</style>
