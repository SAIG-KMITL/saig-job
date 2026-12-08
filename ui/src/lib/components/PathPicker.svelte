<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import { untrack } from 'svelte';
  import ArrowUp from '~icons/material-symbols/arrow-upward';
  import FileIcon from '~icons/material-symbols/draft-outline';
  import Folder from '~icons/material-symbols/folder-outline';
  import { api, ApiError } from '$lib/api';
  import { joinPath, parentPath, visibleEntries } from '$lib/paths';
  import type { FileEntry, FileListReply } from '$lib/types';
  import Button from './Button.svelte';
  import EmptyState from './EmptyState.svelte';
  import Modal from './Modal.svelte';

  // ============================
  // Config
  // ============================

  const LIST_PATH = '/files/list';

  export type PickMode = 'file' | 'dir';

  interface Props {
    open?: boolean;
    mode?: PickMode;
    ext?: string[];
    start: string;
    title?: string;
    onpick: (path: string) => void;
  }

  let { open = $bindable(false), mode = 'file', ext, start, title = 'Choose a file', onpick }: Props = $props();

  // ============================
  // State
  // ============================

  let current = $state('/');
  let entries = $state<FileEntry[]>([]);
  let loading = $state(false);
  let error = $state('');

  const shown = $derived(visibleEntries(entries, ext));

  // ============================
  // Helpers
  // ============================

  function listUrl(path: string): string {
    return `${LIST_PATH}?path=${encodeURIComponent(path)}`;
  }

  function errorText(caught: unknown): string {
    return caught instanceof ApiError ? caught.message : 'Could not open this folder.';
  }

  // ============================
  // Main logic
  // ============================

  async function go(path: string): Promise<void> {
    loading = true;
    error = '';
    try {
      const reply = await api<FileListReply>('GET', listUrl(path));
      current = reply.path;
      entries = reply.entries;
    } catch (caught) {
      error = errorText(caught);
    } finally {
      loading = false;
    }
  }

  function choose(path: string): void {
    onpick(path);
    open = false;
  }

  function activate(entry: FileEntry): void {
    const path = joinPath(current, entry.name);
    if (entry.type !== 'file') {
      void go(path);
      return;
    }
    if (mode === 'file') choose(path);
  }

  $effect(() => {
    if (open) untrack(() => go(start));
  });
</script>

<Modal bind:open {title}>
  {#snippet children()}
    <div class="bar">
      <Button variant="ghost" size="sm" onclick={() => go(parentPath(current))} disabled={loading || current === '/'}>
        <Icon icon={ArrowUp} size={16} />
        Up
      </Button>
      <code class="path" title={current}>{current}</code>
    </div>

    {#if error}
      <p class="error" role="alert">{error}</p>
    {:else if shown.length === 0 && !loading}
      <EmptyState
        title="Nothing here"
        text={ext ? `No folders or ${ext.join(', ')} files.` : 'This folder is empty.'}
      />
    {:else}
      <ul class="list" aria-busy={loading}>
        {#each shown as entry (entry.name)}
          <li>
            <button type="button" class="row" onclick={() => activate(entry)} ondblclick={() => activate(entry)}>
              {#if entry.type === 'file'}
                <Icon icon={FileIcon} size={16} />
              {:else}
                <Icon icon={Folder} size={16} />
              {/if}
              <span class="name">{entry.name}</span>
            </button>
          </li>
        {/each}
      </ul>
    {/if}
  {/snippet}

  {#snippet footer()}
    <Button variant="ghost" onclick={() => (open = false)}>Cancel</Button>
    {#if mode === 'dir'}
      <Button variant="primary" onclick={() => choose(current)} disabled={!current || loading}>Use this folder</Button>
    {/if}
  {/snippet}
</Modal>

<style>
  .bar {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin-bottom: var(--sp-3);
    min-width: 0;
  }

  .path {
    font-family: var(--mono);
    font-size: var(--fs-sm);
    color: var(--text-muted);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .list {
    list-style: none;
    margin: 0;
    padding: 0;
    max-height: 360px;
    overflow: auto;
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    width: 100%;
    padding: 6px var(--sp-3);
    border: 0;
    background: none;
    color: var(--text);
    font: inherit;
    text-align: left;
    cursor: pointer;
  }

  .row:hover {
    background: var(--brand-wash);
  }
  .row:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }

  .name {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .error {
    color: var(--bad);
    margin: 0;
  }
</style>
