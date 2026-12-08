<script lang="ts">
  import Ban from '~icons/material-symbols/block-outline';
  import Copy from '~icons/material-symbols/content-copy-outline';
  import Ellipsis from '~icons/material-symbols/more-horiz';
  import ScrollText from '~icons/material-symbols/article-outline';
  import { api } from '$lib/api';
  import Button from '$lib/components/Button.svelte';
  import Checkbox from '$lib/components/Checkbox.svelte';
  import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Menu from '$lib/components/Menu.svelte';
  import StatusBadge from '$lib/components/StatusBadge.svelte';
  import Table from '$lib/components/Table.svelte';
  import { currentUser } from '$lib/stores/session.svelte';
  import { navigate } from '$lib/stores/route.svelte';
  import { toast } from '$lib/stores/toasts.svelte';
  import type { JobSummary, MenuItem, PageProps } from '$lib/types';
  import { formatGb, formatRunDuration, formatTime } from './jobs/format';
  import {
    activeIds,
    filterJobs,
    isActive,
    jobColumns,
    jobsQueryPath,
    newestFirst,
    toggleId,
    type StatusChip,
  } from './jobs/jobList';
  import JobsToolbar from './jobs/JobsToolbar.svelte';

  // ============================
  // Config
  // ============================

  const POLL_MS = 3000;

  // ============================
  // Types
  // ============================

  interface JobsReply {
    jobs: JobSummary[];
  }

  // ============================
  // State
  // ============================

  let props: PageProps = $props();
  let jobs = $state<JobSummary[]>([]);
  let loaded = $state(false);
  let nowS = $state(Date.now() / 1000);
  let q = $state('');
  let chip = $state<StatusChip>('all');
  let everyone = $state(false);
  let selected = $state<Set<number>>(new Set());
  let pending = $state<number[]>([]);
  let confirmOpen = $state(false);

  // ============================
  // Derived
  // ============================

  const isAdmin = $derived(currentUser()?.is_admin ?? false);
  const visible = $derived(newestFirst(filterJobs(jobs, { q, chip })));
  const columns = $derived(jobColumns(everyone));
  const selectedActive = $derived(activeIds(jobs).filter((id) => selected.has(id)));
  const confirmTitle = $derived(pending.length === 1 ? `Cancel job #${pending[0]}?` : `Cancel ${pending.length} jobs?`);
  const confirmMessage = $derived(
    pending.length === 1
      ? `Job #${pending[0]} stops and its GPU memory is freed.`
      : `${pending.length} selected jobs stop and their GPU memory is freed.`,
  );

  // ============================
  // Helpers
  // ============================

  async function refresh(): Promise<void> {
    if (document.hidden) return;
    const reply = await api<JobsReply>('GET', jobsQueryPath(everyone)).catch(() => null);
    if (!reply) return;
    jobs = reply.jobs;
    nowS = Date.now() / 1000;
    loaded = true;
  }

  function askCancel(ids: number[]): void {
    if (ids.length === 0) return;
    pending = ids;
    confirmOpen = true;
  }

  async function cancelJobs(): Promise<void> {
    const ids = pending;
    const results = await Promise.allSettled(ids.map((id) => api('POST', `/jobs/${id}/cancel`)));
    const failed = results.filter((result) => result.status === 'rejected').length;
    toast(`Cancelled ${ids.length - failed} of ${ids.length}`, failed > 0 ? 'warn' : 'ok');
    selected = new Set();
    await refresh();
  }

  function itemsFor(job: JobSummary): MenuItem[] {
    const items: MenuItem[] = [
      { label: 'View logs', icon: ScrollText, onselect: () => navigate(`/jobs/${job.id}?tab=logs`) },
      { label: 'Clone', icon: Copy, onselect: () => navigate(`/submit?clone=${job.id}`) },
    ];
    if (isActive(job.status))
      items.push({ label: 'Cancel', icon: Ban, danger: true, onselect: () => askCancel([job.id]) });
    return items;
  }

  function stopRowClick(event: MouseEvent): void {
    event.stopPropagation();
  }

  function clearSelection(): void {
    selected = new Set();
  }

  function setSelected(id: number, on: boolean): void {
    selected = toggleId(selected, id, on);
  }

  // ============================
  // Effects
  // ============================

  $effect(() => {
    void everyone;
    void refresh();
    const timer = setInterval(refresh, POLL_MS);
    return () => clearInterval(timer);
  });
</script>

<div class="page">
  <h1 class="title">Jobs</h1>

  <JobsToolbar bind:q bind:chip bind:everyone showEveryone={isAdmin} />

  {#if selected.size > 0}
    <div class="bulk" role="status">
      <span>{selected.size} selected</span>
      <Button
        size="sm"
        variant="danger"
        disabled={selectedActive.length === 0}
        onclick={() => askCancel(selectedActive)}
      >
        Cancel selected
      </Button>
      <Button size="sm" variant="ghost" onclick={clearSelection}>Clear</Button>
    </div>
  {/if}

  {#if loaded}
    <Table {columns} rows={visible} rowKey={(job) => job.id} onrowclick={(job) => navigate(`/jobs/${job.id}`)}>
      {#snippet cell(job, key)}
        {#if key === 'select'}
          <span class="stop" role="presentation" onclick={stopRowClick}>
            <Checkbox bind:checked={() => selected.has(job.id), (on) => setSelected(job.id, on)} />
          </span>
        {:else if key === 'id'}
          <span class="mono">#{job.id}</span>
        {:else if key === 'name'}
          {job.name}
        {:else if key === 'status'}
          <StatusBadge status={job.status} />
        {:else if key === 'vram'}
          <span class="num">{formatGb(job.vram)}</span>
        {:else if key === 'owner'}
          {job.owner}
        {:else if key === 'started'}
          <div>{formatTime(job.started_at)}</div>
          <div class="muted">{formatRunDuration(job.started_at, job.finished_at, nowS)}</div>
        {:else if key === 'exit'}
          <span class="num">{job.exit_code ?? '—'}</span>
        {:else if key === 'actions'}
          <span class="stop" role="presentation" onclick={stopRowClick}>
            <Menu label="Actions for job {job.id}" items={itemsFor(job)}>
              {#snippet trigger()}<IconButton label="Actions" icon={Ellipsis} />{/snippet}
            </Menu>
          </span>
        {/if}
      {/snippet}
      {#snippet empty()}
        {#if jobs.length === 0}
          <EmptyState title="No jobs yet" text="Submit a command or a notebook to run it on the GPU.">
            {#snippet action()}<Button variant="primary" onclick={() => navigate('/submit')}>New job</Button>{/snippet}
          </EmptyState>
        {:else}
          Nothing matches the filter.
        {/if}
      {/snippet}
    </Table>
  {/if}

  <ConfirmDialog
    bind:open={confirmOpen}
    title={confirmTitle}
    message={confirmMessage}
    confirmLabel="Cancel jobs"
    danger
    onconfirm={cancelJobs}
  />
</div>

<style>
  .page {
    display: flex;
    flex-direction: column;
  }
  .title {
    font-size: var(--fs-xl);
    margin-bottom: var(--sp-4);
  }
  .bulk {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    margin-bottom: var(--sp-3);
    padding: var(--sp-2) var(--sp-3);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
    background: var(--brand-wash);
    font-size: var(--fs-sm);
  }
  .mono {
    font-family: var(--mono);
  }
  .num {
    font-variant-numeric: tabular-nums;
  }
  .muted {
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
  .stop {
    display: inline-flex;
  }
</style>
