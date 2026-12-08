<script lang="ts">
  import Button from '$lib/components/Button.svelte';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import StatusBadge from '$lib/components/StatusBadge.svelte';
  import Table from '$lib/components/Table.svelte';
  import { formatDuration, formatGb, jobDurationS, nowSeconds } from '$lib/format';
  import { navigate } from '$lib/stores/route.svelte';
  import type { Column, JobSummary } from '$lib/types';

  interface Props {
    jobs: JobSummary[];
  }

  let { jobs }: Props = $props();

  const COLUMNS: Column<JobSummary>[] = [
    { key: 'id', label: 'ID' },
    { key: 'name', label: 'Name' },
    { key: 'status', label: 'Status' },
    { key: 'vram', label: 'VRAM', align: 'right' },
    { key: 'time', label: 'Time', align: 'right' },
    { key: 'actions', label: '', align: 'right' },
  ];
</script>

<section class="recent">
  <header class="head">
    <h2 class="title">Recent jobs</h2>
    <a class="more" href="#/jobs">View all</a>
  </header>
  <Table columns={COLUMNS} rows={jobs} rowKey={(job) => job.id}>
    {#snippet cell(job, key)}
      {#if key === 'id'}<span class="mono">#{job.id}</span>
      {:else if key === 'name'}{job.name}
      {:else if key === 'status'}<StatusBadge status={job.status} />
      {:else if key === 'vram'}{formatGb(job.vram)}
      {:else if key === 'time'}{formatDuration(jobDurationS(job, nowSeconds()))}
      {:else}<Button variant="ghost" size="sm" onclick={() => navigate(`/jobs/${job.id}`)}>Open</Button>
      {/if}
    {/snippet}
    {#snippet empty()}
      <EmptyState title="No jobs yet" text="Submit a job to run it on the GPU.">
        {#snippet action()}
          <Button variant="primary" size="sm" onclick={() => navigate('/submit')}>New job</Button>
        {/snippet}
      </EmptyState>
    {/snippet}
  </Table>
</section>

<style>
  .recent {
    display: grid;
    gap: var(--sp-3);
  }
  .head {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
  }
  .title {
    font-size: var(--fs-lg);
  }
  .more {
    font-size: var(--fs-sm);
    color: var(--accent);
    text-decoration: none;
  }
  .mono {
    font-family: var(--mono);
    color: var(--text-muted);
  }
</style>
