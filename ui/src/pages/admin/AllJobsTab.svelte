<script lang="ts">
  import Button from '$lib/components/Button.svelte';
  import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import StatusBadge from '$lib/components/StatusBadge.svelte';
  import Table from '$lib/components/Table.svelte';
  import { formatDuration, formatGb, jobDurationS, nowSeconds } from '$lib/utils/format';
  import type { Column, JobSummary } from '$lib/api/types';
  import { isActive } from './admin';

  interface Props {
    jobs: JobSummary[];
    oncancel: (job: JobSummary) => void;
  }

  let { jobs, oncancel }: Props = $props();

  let confirmOpen = $state(false);
  let target = $state<JobSummary | null>(null);

  const COLUMNS: Column<JobSummary>[] = [
    { key: 'id', label: 'ID', sortable: true, value: (job) => job.id },
    { key: 'name', label: 'Name' },
    { key: 'owner', label: 'Owner', sortable: true, value: (job) => job.owner },
    { key: 'status', label: 'Status', sortable: true, value: (job) => job.status },
    { key: 'vram', label: 'VRAM', align: 'right', sortable: true, value: (job) => job.vram },
    { key: 'time', label: 'Time', align: 'right' },
    { key: 'actions', label: '', align: 'right' },
  ];

  function askCancel(job: JobSummary): void {
    target = job;
    confirmOpen = true;
  }

  function confirmCancel(): void {
    if (target) oncancel(target);
  }
</script>

<Table columns={COLUMNS} rows={jobs} rowKey={(job) => job.id}>
  {#snippet cell(job, key)}
    {#if key === 'id'}<span class="mono">#{job.id}</span>
    {:else if key === 'name'}{job.name}
    {:else if key === 'owner'}{job.owner}
    {:else if key === 'status'}<StatusBadge status={job.status} />
    {:else if key === 'vram'}{formatGb(job.vram)}
    {:else if key === 'time'}{formatDuration(jobDurationS(job, nowSeconds()))}
    {:else if isActive(job)}<Button variant="danger" size="sm" onclick={() => askCancel(job)}>Cancel</Button>
    {/if}
  {/snippet}
  {#snippet empty()}
    <EmptyState title="No jobs" text="No user has submitted a job yet." />
  {/snippet}
</Table>

<ConfirmDialog
  bind:open={confirmOpen}
  title="Cancel job"
  message={target ? `Cancel job #${target.id} "${target.name}" of ${target.owner}?` : ''}
  confirmLabel="Cancel job"
  danger
  onconfirm={confirmCancel}
/>

<style>
  .mono {
    font-family: var(--mono);
    color: var(--text-muted);
  }
</style>
