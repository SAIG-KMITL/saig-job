<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import EllipsisVertical from '~icons/material-symbols/more-vert';
  import IconButton from '$lib/components/IconButton.svelte';
  import Table from '$lib/components/Table.svelte';
  import Checkbox from '$lib/components/Checkbox.svelte';
  import type { Column } from '$lib/api/types';
  import type { FileEntry } from '$lib/api/files';
  import { formatExact, formatMode, formatOctal, formatRelative, formatSize, showEdgeSpaces } from './entries';
  import { iconFor } from './icons';
  import type { RowHandlers } from './rows';
  import type { OptionalColumn } from './layout';

  // ============================
  // Types
  // ============================
  interface Props {
    rows: FileEntry[];
    pathOf: (entry: FileEntry) => string;
    selected: Set<string>;
    dropTarget: string | null;
    handlers: RowHandlers;
    hiddenColumns: OptionalColumn[];
  }

  // ============================
  // Config
  // ============================
  const COLUMNS: Column<FileEntry>[] = [
    { key: 'select', label: '' },
    { key: 'name', label: 'Name' },
    { key: 'size', label: 'Size', align: 'right' },
    { key: 'modified', label: 'Modified' },
    { key: 'mode', label: 'Perms' },
    { key: 'actions', label: '' },
  ];

  // ============================
  // State
  // ============================
  let { rows, pathOf, selected, dropTarget, handlers, hiddenColumns }: Props = $props();
  const columns = $derived(COLUMNS.filter((column) => !hiddenColumns.some((hidden) => hidden === column.key)));
  const selectedVisible = $derived(rows.filter((e) => selected.has(pathOf(e))).length);
  const allSelected = $derived(rows.length > 0 && selectedVisible === rows.length);
  const someSelected = $derived(selectedVisible > 0 && !allSelected);

  // ============================
  // Helpers
  // ============================
  function rowAttrs(entry: FileEntry): Record<string, unknown> {
    const path = pathOf(entry);
    return {
      'aria-selected': selected.has(path),
      'data-drop': dropTarget === path,
      draggable: true,
      ondragstart: (event: DragEvent) => handlers.dragStart(entry, event),
      ondragover: (event: DragEvent) => handlers.dragOver(entry, event),
      ondragleave: () => handlers.dragLeave(entry),
      ondrop: (event: DragEvent) => handlers.drop(entry, event),
      ondblclick: () => handlers.open(entry),
      oncontextmenu: (event: MouseEvent) => {
        event.preventDefault();
        handlers.context(entry, event.clientX, event.clientY);
      },
    };
  }

  function stopRowClick(event: MouseEvent): void {
    event.stopPropagation();
  }

  function openMore(event: MouseEvent, entry: FileEntry): void {
    event.stopPropagation();
    const button = event.currentTarget as HTMLElement;
    handlers.more(entry, button.getBoundingClientRect());
  }
</script>

<div class="files-list">
  <Table
    framed={false}
    {columns}
    {rows}
    rowKey={(row) => row.name}
    onrowclick={(row, event) => handlers.click(row, event)}
    {rowAttrs}
  >
    {#snippet headCell(key)}
      {#if key === 'select'}
        <Checkbox
          disabled={rows.length === 0}
          bind:checked={() => allSelected, (on) => (on ? handlers.selectAll() : handlers.clear())}
          bind:indeterminate={() => someSelected, () => {}}
        >
          <span class="sr-only">Select all</span>
        </Checkbox>
      {:else}
        {COLUMNS.find((c) => c.key === key)?.label ?? ''}
      {/if}
    {/snippet}
    {#snippet cell(row, key)}
      {#if key === 'select'}
        <span class="stop" role="presentation" onclick={stopRowClick}>
          <Checkbox bind:checked={() => selected.has(pathOf(row)), () => handlers.toggle(row)}>
            <span class="sr-only">Select {row.name}</span>
          </Checkbox>
        </span>
      {:else if key === 'name'}
        <span class="name">
          <Icon icon={iconFor(row)} size={18} /><span class="label" title={row.name}>{showEdgeSpaces(row.name)}</span>
        </span>
      {:else if key === 'size'}
        <span class="muted tnum">{row.type === 'dir' ? '—' : formatSize(row.size)}</span>
      {:else if key === 'modified'}
        <span class="muted" title={formatExact(row.mtime)}>{formatRelative(row.mtime, Date.now())}</span>
      {:else if key === 'mode'}
        <span class="mono muted" title={formatOctal(row.mode)}>{formatMode(row.mode, row.type)}</span>
      {:else}
        <IconButton
          label="More actions for {row.name}"
          icon={EllipsisVertical}
          size={16}
          onclick={(event) => openMore(event, row)}
        />
      {/if}
    {/snippet}
  </Table>
</div>

<style>
  .files-list {
    min-height: 0;
  }
  .files-list :global(th) {
    height: 36px;
  }
  .files-list :global(td) {
    height: 44px;
    font-size: 14px;
    white-space: nowrap;
  }
  .files-list :global(tbody tr:not(.empty-row)[aria-selected='true']) {
    background: color-mix(in srgb, var(--brand) 16%, var(--panel));
  }
  .files-list :global(tbody tr:not(.empty-row)[aria-selected='true']:hover) {
    background: color-mix(in srgb, var(--brand) 22%, var(--panel));
  }
  .files-list :global(th:first-child),
  .files-list :global(td:first-child) {
    width: 48px;
    padding-right: 0;
  }
  .stop {
    display: inline-flex;
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
    white-space: nowrap;
  }
  .files-list :global(tr[data-drop='true']) {
    outline: 2px dashed var(--brand);
    outline-offset: -2px;
  }
  .name {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
  }
  .label {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .muted {
    color: var(--text-muted);
  }
  .mono {
    font-family: var(--mono);
    font-size: var(--fs-sm);
  }
  .tnum {
    font-variant-numeric: tabular-nums;
  }
</style>
