<script lang="ts" generics="T">
  import type { Snippet } from 'svelte';
  import { nextSort, sortRows, type SortState } from '$lib/table';
  import type { Column } from '$lib/types';

  interface Props {
    columns: Column<T>[];
    rows: T[];
    rowKey: (row: T) => string | number;
    cell: Snippet<[T, string]>;
    empty?: Snippet;
    onrowclick?: (row: T, event: MouseEvent) => void;
    rowAttrs?: (row: T) => Record<string, unknown>;
  }

  let { columns, rows, rowKey, cell, empty, onrowclick, rowAttrs }: Props = $props();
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

<div class="table-wrap">
  <table class="table">
    <thead>
      <tr>
        {#each columns as column (column.key)}
          <th
            class:right={column.align === 'right'}
            aria-sort={sort?.key === column.key ? (sort.dir === 'asc' ? 'ascending' : 'descending') : 'none'}
          >
            {#if column.sortable}
              <button class="sort" onclick={() => toggleSort(column.key)}>
                {column.label}{sort?.key === column.key ? (sort.dir === 'asc' ? ' ▲' : ' ▼') : ''}
              </button>
            {:else}
              {column.label}
            {/if}
          </th>
        {/each}
      </tr>
    </thead>
    <tbody>
      {#each sorted as row (rowKey(row))}
        <tr class:clickable={!!onrowclick} {...rowAttrs?.(row)} onclick={(event) => onrowclick?.(row, event)}>
          {#each columns as column (column.key)}
            <td class:right={column.align === 'right'} data-label={column.label}>{@render cell(row, column.key)}</td>
          {/each}
        </tr>
      {:else}
        <tr>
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
    border: 1px solid var(--border);
    border-radius: var(--r-lg);
    background: var(--surface);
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
    padding: var(--sp-2) var(--sp-4);
    text-align: left;
    font-size: var(--fs-xs);
    font-weight: 600;
    color: var(--text-muted);
    background: var(--surface);
    border-bottom: 1px solid var(--border);
  }
  td {
    padding: var(--sp-3) var(--sp-4);
    border-bottom: 1px solid var(--border);
  }
  tbody tr:last-child td {
    border-bottom: 0;
  }
  tbody tr:hover {
    background: var(--surface-2);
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
    box-shadow: var(--focus);
    border-radius: var(--r-sm);
  }
  .empty-cell {
    text-align: center;
    color: var(--text-muted);
  }
  @media (max-width: 767px) {
    .table-wrap {
      overflow: visible;
      background: none;
      border: 0;
    }
    thead {
      display: none;
    }
    table,
    tbody,
    tr,
    td {
      display: block;
      width: 100%;
    }
    tr {
      margin-bottom: var(--sp-3);
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--r-lg);
    }
    td {
      display: flex;
      justify-content: space-between;
      gap: var(--sp-3);
      border-bottom: 1px solid var(--border);
    }
    td:last-child {
      border-bottom: 0;
    }
    td::before {
      content: attr(data-label);
      color: var(--text-muted);
      font-size: var(--fs-xs);
    }
    .empty-cell {
      display: block;
    }
    .empty-cell::before {
      content: none;
    }
  }
</style>
