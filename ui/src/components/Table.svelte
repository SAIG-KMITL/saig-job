<script lang="ts" generics="T">
  import type { Snippet } from 'svelte';
  import { nextSort, sortRows, type SortState } from '$lib/utils/table';
  import type { Column } from '$lib/api/types';
  import { flash } from './motion';

  interface Props {
    columns: Column<T>[];
    rows: T[];
    rowKey: (row: T) => string | number;
    cell: Snippet<[T, string]>;
    headCell?: Snippet<[string]>;
    empty?: Snippet;
    onrowclick?: (row: T, event: MouseEvent) => void;
    rowAttrs?: (row: T) => Record<string, unknown>;
    framed?: boolean;
  }

  let { columns, rows, rowKey, cell, headCell, empty, onrowclick, rowAttrs, framed = true }: Props = $props();
  let sort = $state<SortState | null>(null);

  const valueOf = (row: T, key: string): string | number => {
    const column = columns.find((col) => col.key === key);
    return column?.value ? column.value(row) : '';
  };
  const sorted = $derived(sortRows(rows, sort, valueOf));

  function toggleSort(key: string): void {
    sort = nextSort(sort, key);
  }
</script>

<div class="table-wrap" class:framed>
  <table class="table">
    <thead>
      <tr>
        {#each columns as column (column.key)}
          <th
            class:right={column.align === 'right'}
            aria-sort={sort?.key === column.key ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}
          >
            {#if column.sortable}
              <button type="button" class="sort" onclick={() => toggleSort(column.key)}>
                {column.label}{sort?.key === column.key ? (sort.dir === 'asc' ? ' ▲' : ' ▼') : ''}
              </button>
            {:else if headCell}
              {@render headCell(column.key)}
            {:else}
              {column.label}
            {/if}
          </th>
        {/each}
      </tr>
    </thead>
    <tbody>
      {#each sorted as row (rowKey(row))}
        <tr class:clickable={!!onrowclick} in:flash {...rowAttrs?.(row)} onclick={(event) => onrowclick?.(row, event)}>
          {#each columns as column (column.key)}
            <td class:right={column.align === 'right'} data-label={column.label}>{@render cell(row, column.key)}</td>
          {/each}
        </tr>
      {:else}
        <tr class="empty-row">
          <td colspan={columns.length} class="empty-cell">
            {#if empty}{@render empty()}{/if}
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>

<style>
  .table-wrap {
    overflow: auto;
    background: var(--panel);
  }
  .table-wrap.framed {
    border: 1.5px solid var(--brand-line);
    border-radius: var(--r-panel);
  }
  .table {
    width: 100%;
    border-collapse: collapse;
    font-size: var(--fs-md);
  }
  th {
    position: sticky;
    top: 0;
    z-index: 1;
    height: 40px;
    padding: 0 var(--sp-4);
    text-align: left;
    font-size: var(--fs-sm);
    font-weight: 400;
    color: var(--text-caption);
    background: var(--panel);
  }
  td {
    height: 72px;
    padding: 0 var(--sp-4);
    text-align: left;
  }
  tbody tr:nth-child(even) {
    background: color-mix(in srgb, var(--brand-wash) 50%, var(--panel));
  }
  tbody tr:not(.empty-row):hover {
    background: color-mix(in srgb, var(--brand) 10%, transparent);
  }
  .clickable {
    cursor: pointer;
  }
  .right {
    text-align: right;
  }
  .sort {
    border: 0;
    padding: 0;
    background: none;
    font: inherit;
    color: inherit;
  }
  .sort:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .empty-cell {
    height: auto;
    padding: var(--sp-5) var(--sp-4);
    text-align: center;
    color: var(--text-muted);
  }
</style>
