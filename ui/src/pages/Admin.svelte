<script lang="ts">
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  import { createPoller, LIVE_POLL_MS } from '$lib/poll';
  import { toast } from '$lib/stores/toasts.svelte';
  import Tabs from '$lib/components/Tabs.svelte';
  import type { GpuReply, JobSummary, JobsReply, PageProps } from '$lib/types';
  import AllJobsTab from './admin/AllJobsTab.svelte';
  import UsersTab from './admin/UsersTab.svelte';
  import SystemTab from './admin/SystemTab.svelte';
  import { ADMIN_TABS } from './admin/admin';

  let props: PageProps = $props();

  let activeTab = $state(ADMIN_TABS[0].id);
  let jobs = $state<JobSummary[]>([]);
  let gpu = $state<GpuReply | null>(null);
  let daemonOk = $state<boolean | null>(null);

  async function refresh(): Promise<void> {
    const [nextJobs, nextGpu] = await Promise.all([
      api<JobsReply>('GET', '/admin/jobs').catch(() => null),
      api<GpuReply>('GET', '/gpu').catch(() => null),
    ]);
    if (nextJobs) jobs = nextJobs.jobs;
    if (nextGpu) gpu = nextGpu;
    daemonOk = nextGpu !== null;
  }

  async function cancelJob(job: JobSummary): Promise<void> {
    try {
      await api('POST', `/admin/jobs/${job.id}/cancel`);
      toast(`Job #${job.id} cancelled`, 'ok');
      await refresh();
    } catch (error) {
      toast(error instanceof Error ? error.message : 'Cancel failed', 'danger');
    }
  }

  onMount(() => {
    const poller = createPoller(refresh, LIVE_POLL_MS);
    poller.start();
    return () => poller.stop();
  });
</script>

<h1 class="title">Admin</h1>

<div class="tabs">
  <Tabs tabs={ADMIN_TABS} bind:active={activeTab} />
</div>

{#if activeTab === 'jobs'}
  <AllJobsTab {jobs} oncancel={cancelJob} />
{:else if activeTab === 'users'}
  <UsersTab {jobs} />
{:else}
  <SystemTab {gpu} {daemonOk} />
{/if}

<style>
  .title {
    font-size: var(--fs-2xl);
    margin-bottom: var(--sp-4);
  }
  .tabs {
    margin-bottom: var(--sp-4);
  }
</style>
