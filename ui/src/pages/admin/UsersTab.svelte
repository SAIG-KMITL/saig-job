<script lang="ts">
  import EmptyState from '$lib/components/EmptyState.svelte';
  import Table from '$lib/components/Table.svelte';
  import { formatGb } from '$lib/utils/format';
  import type { Column, JobSummary } from '$lib/api/types';
  import { userRows, type UserRow } from './admin';

  interface Props {
    jobs: JobSummary[];
  }

  let { jobs }: Props = $props();

  const rows = $derived(userRows(jobs));

  const COLUMNS: Column<UserRow>[] = [
    { key: 'owner', label: 'User', sortable: true, value: (row) => row.owner },
    { key: 'running', label: 'Running', align: 'right', sortable: true, value: (row) => row.running },
    { key: 'queued', label: 'Queued', align: 'right', sortable: true, value: (row) => row.queued },
    { key: 'vram', label: 'VRAM in use', align: 'right', sortable: true, value: (row) => row.vram },
  ];
</script>

<Table columns={COLUMNS} {rows} rowKey={(row) => row.owner}>
  {#snippet cell(row, key)}
    {#if key === 'owner'}{row.owner}
    {:else if key === 'running'}{row.running}
    {:else if key === 'queued'}{row.queued}
    {:else}{formatGb(row.vram)}
    {/if}
  {/snippet}
  {#snippet empty()}
    <EmptyState title="No users" text="Users appear once they have jobs." />
  {/snippet}
</Table>
