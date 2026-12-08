<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import EllipsisVertical from '~icons/material-symbols/more-vert';
  import IconButton from '$lib/components/IconButton.svelte';
  import Table from '$lib/components/Table.svelte';
  import type { Column } from '$lib/types';
  import type { FileEntry } from '$lib/filesApi';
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
    {#snippet cell(row, key)}
      {#if key === 'name'}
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
  .files-list :global(tr[aria-selected='true']) {
    background: var(--brand-wash);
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
