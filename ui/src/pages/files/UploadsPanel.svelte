<script lang="ts">
  import Check from '~icons/material-symbols/check';
  import ChevronDown from '~icons/material-symbols/keyboard-arrow-down';
  import ChevronUp from '~icons/material-symbols/keyboard-arrow-up';
  import X from '~icons/material-symbols/close';
  import Button from '$lib/components/Button.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import { formatSize } from './entries';
  import { baseName } from './paths';
  import { progressRatio, type UploadItem } from '$lib/uploads';
  import type { UploadRow } from './uploadStore.svelte';

  // ============================
  // Types
  // ============================
  interface Props {
    rows: UploadRow[];
    oncancel: (id: number) => void;
    onretry: (id: number) => void;
    onclear: () => void;
  }

  // ============================
  // State
  // ============================
  let { rows, oncancel, onretry, onclear }: Props = $props();
  let collapsed = $state(false);
  const active = $derived(rows.filter((row) => row.status === 'queued' || row.status === 'uploading').length);

  // ============================
  // Helpers
  // ============================
  function percent(row: UploadItem): number {
    return Math.round(progressRatio(row) * 100);
  }

  function statusText(row: UploadRow): string {
    if (row.status === 'uploading')
      return `${formatSize(row.sent)} of ${formatSize(row.size)} · ${formatSize(row.speed)}/s`;
    if (row.status === 'queued') return 'Waiting';
    if (row.status === 'done') return 'Done';
    if (row.status === 'cancelled') return 'Cancelled';
    return row.error ?? 'Failed';
  }
</script>

{#if rows.length > 0}
  <section class="panel" class:collapsed aria-label="Uploads">
    <header class="head">
      <span class="title">Uploads · {active} active</span>
      <div class="tools">
        <IconButton label="Clear finished" icon={Check} size={16} onclick={onclear} />
        <IconButton
          label={collapsed ? 'Expand uploads' : 'Collapse uploads'}
          icon={collapsed ? ChevronUp : ChevronDown}
          size={16}
          onclick={() => (collapsed = !collapsed)}
        />
      </div>
    </header>
    {#if !collapsed}
      <ul class="list">
        {#each rows as row (row.id)}
          <li class="row">
            <div class="line">
              <span class="name" title={row.path}>{baseName(row.path)}</span>
              {#if row.status === 'queued' || row.status === 'uploading'}
                <IconButton label="Cancel {baseName(row.path)}" icon={X} size={14} onclick={() => oncancel(row.id)} />
              {/if}
            </div>
            <div class="bar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent(row)}>
              <span class="fill" class:error={row.status === 'error'} style:width="{percent(row)}%"></span>
            </div>
            <div class="line meta">
              <span class="status" class:error={row.status === 'error'}>{statusText(row)}</span>
              {#if row.status === 'error'}
                <Button size="sm" variant="secondary" onclick={() => onretry(row.id)}>Retry</Button>
              {/if}
            </div>
          </li>
        {/each}
      </ul>
    {/if}
  </section>
{/if}

<style>
  .panel {
    position: fixed;
    right: var(--sp-5);
    bottom: var(--sp-5);
    z-index: 50;
    width: 360px;
    max-height: 60vh;
    display: flex;
    flex-direction: column;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--r-lg);
    box-shadow: var(--shadow);
    overflow: hidden;
  }
  .panel.collapsed {
    max-height: none;
  }
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: var(--sp-2) var(--sp-3);
    border-bottom: 1px solid var(--border);
  }
  .title {
    font-size: var(--fs-sm);
    font-weight: 600;
  }
  .tools {
    display: flex;
    gap: var(--sp-1);
  }
  .list {
    list-style: none;
    margin: 0;
    padding: var(--sp-2) var(--sp-3);
    overflow: auto;
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
  }
  .row {
    display: flex;
    flex-direction: column;
    gap: var(--sp-1);
  }
  .line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-2);
    min-width: 0;
  }
  .name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: var(--fs-sm);
  }
  .bar {
    height: 6px;
    background: var(--surface-3);
    border-radius: 999px;
    overflow: hidden;
  }
  .fill {
    display: block;
    height: 100%;
    background: var(--accent);
    transition: width var(--dur) var(--ease);
  }
  .fill.error {
    background: var(--danger);
  }
  .meta {
    font-size: var(--fs-xs);
    color: var(--text-muted);
  }
  .status.error {
    color: var(--danger);
  }
  @media (prefers-reduced-motion: reduce) {
    .fill {
      transition: none;
    }
  }
</style>
