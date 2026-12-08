<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import { untrack } from 'svelte';
  import ArrowUp from '~icons/material-symbols/arrow-upward';
  import EditIcon from '~icons/material-symbols/edit-outline';
  import FileIcon from '~icons/material-symbols/draft-outline';
  import Folder from '~icons/material-symbols/folder-outline';
  import { api, ApiError } from '$lib/api';
  import { joinPath, matchesExt, parentPath, visibleEntries } from '$lib/paths';
  import { currentUser } from '$lib/stores/session.svelte';
  import type { FileEntry, FileEntryType, FileListReply } from '$lib/types';
  import Button from './Button.svelte';
  import EmptyState from './EmptyState.svelte';
  import Field from './Field.svelte';
  import IconButton from './IconButton.svelte';
  import Input from './Input.svelte';
  import Modal from './Modal.svelte';
  import { folderText, resolvePath, wrongExtText } from './pathPicker';

  // ============================
  // Config
  // ============================

  const LIST_PATH = '/files/list';
  const FIELD_ID = 'path-picker-field';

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
  let fieldValue = $state('');
  let fieldError = $state('');
  let editingPath = $state(false);
  let pathDraft = $state('');
  let pathError = $state('');

  const shown = $derived(visibleEntries(entries, ext));
  const home = currentUser()?.home ?? '';
  const primaryLabel = $derived(mode === 'dir' ? 'Choose folder' : 'Choose');

  // ============================
  // Helpers
  // ============================

  function listUrl(path: string): string {
    return `${LIST_PATH}?path=${encodeURIComponent(path)}`;
  }

  function errorText(caught: unknown): string {
    return caught instanceof ApiError ? caught.message : 'Could not open this folder.';
  }

  function baseName(path: string): string {
    return path.slice(path.lastIndexOf('/') + 1);
  }

  async function entryKind(target: string): Promise<FileEntryType | null> {
    if (target === '/') return 'dir';
    const reply = await api<FileListReply>('GET', listUrl(parentPath(target)));
    const name = baseName(target);
    return reply.entries.find((entry) => entry.name === name)?.type ?? null;
  }

  // ============================
  // Main logic
  // ============================

  async function load(path: string): Promise<string> {
    loading = true;
    try {
      const reply = await api<FileListReply>('GET', listUrl(path));
      current = reply.path;
      entries = reply.entries;
      fieldValue = folderText(reply.path);
      fieldError = '';
      return '';
    } catch (caught) {
      return errorText(caught);
    } finally {
      loading = false;
    }
  }

  async function go(path: string): Promise<void> {
    error = await load(path);
  }

  function choose(path: string): void {
    onpick(path);
    open = false;
  }

  function select(entry: FileEntry): void {
    const path = joinPath(current, entry.name);
    if (entry.type !== 'file') {
      void go(path);
      return;
    }
    fieldValue = path;
    fieldError = '';
  }

  function pickFile(entry: FileEntry): void {
    if (entry.type === 'file' && mode === 'file') choose(joinPath(current, entry.name));
  }

  async function submitField(): Promise<void> {
    if (!fieldValue.trim()) return;
    const target = resolvePath(fieldValue, current, home);
    try {
      const kind = await entryKind(target);
      if (kind === null) {
        fieldError = 'Nothing exists at this path.';
      } else if (kind !== 'file') {
        if (mode === 'dir') choose(target);
        else fieldError = await load(target);
      } else if (mode === 'dir') {
        fieldError = 'Choose a folder.';
      } else if (!matchesExt(target, ext)) {
        fieldError = wrongExtText(ext ?? []);
      } else {
        choose(target);
      }
    } catch (caught) {
      fieldError = errorText(caught);
    }
  }

  function startPathEdit(): void {
    pathDraft = current;
    pathError = '';
    editingPath = true;
  }

  function cancelPathEdit(): void {
    editingPath = false;
    pathError = '';
  }

  async function submitPath(): Promise<void> {
    pathError = await load(resolvePath(pathDraft, current, home));
    if (pathError === '') editingPath = false;
  }

  function onPathKeydown(event: KeyboardEvent): void {
    if (event.key !== 'Escape') return;
    event.stopPropagation();
    cancelPathEdit();
  }

  $effect(() => {
    if (open) {
      untrack(() => {
        editingPath = false;
        void go(start);
      });
    }
  });
</script>

<Modal bind:open {title}>
  {#snippet children()}
    <div class="bar">
      <Button variant="ghost" size="sm" onclick={() => go(parentPath(current))} disabled={loading || current === '/'}>
        <Icon icon={ArrowUp} size={16} />
        Up
      </Button>
      {#if editingPath}
        <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
        <form
          class="path-form"
          onsubmit={(event) => {
            event.preventDefault();
            void submitPath();
          }}
          onkeydown={onPathKeydown}
          onfocusout={cancelPathEdit}
        >
          <Input bind:value={pathDraft} mono autofocus invalid={pathError !== ''} />
          {#if pathError}
            <p class="error" role="alert">{pathError}</p>
          {/if}
        </form>
      {:else}
        <button type="button" class="path" title="Edit path" onclick={startPathEdit}>{current}</button>
        <IconButton label="Edit path" icon={EditIcon} size={16} onclick={startPathEdit} />
      {/if}
    </div>

    <div class="body">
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
              <button type="button" class="row" onclick={() => select(entry)} ondblclick={() => pickFile(entry)}>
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
    </div>

    <form
      class="pick"
      onsubmit={(event) => {
        event.preventDefault();
        void submitField();
      }}
    >
      <Field label="Path" id={FIELD_ID} error={fieldError}>
        <Input id={FIELD_ID} bind:value={fieldValue} mono invalid={fieldError !== ''} />
      </Field>
    </form>
  {/snippet}

  {#snippet footer()}
    <Button variant="ghost" onclick={() => (open = false)}>Cancel</Button>
    <Button variant="primary" onclick={() => submitField()} disabled={!fieldValue.trim() || loading}>
      {primaryLabel}
    </Button>
  {/snippet}
</Modal>

<style>
  .bar {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-height: 44px;
    margin-bottom: var(--sp-3);
    min-width: 0;
  }

  .path {
    flex: 1;
    min-width: 0;
    padding: 0;
    border: 0;
    background: none;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    color: var(--text-muted);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    text-align: left;
    cursor: pointer;
  }

  .path-form {
    position: relative;
    flex: 1;
    min-width: 0;
  }

  .path-form .error {
    position: absolute;
    top: 100%;
    left: 0;
    margin-top: 2px;
    background: var(--panel);
  }

  .body {
    display: flex;
    flex-direction: column;
    height: 360px;
    min-height: 0;
    margin-bottom: var(--sp-3);
  }

  .list {
    flex: 1;
    min-height: 0;
    list-style: none;
    margin: 0;
    padding: 0;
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

  .pick {
    position: relative;
  }

  .pick :global(.msg) {
    position: absolute;
    top: 100%;
    left: 0;
    margin-top: 2px;
    background: var(--panel);
  }

  .error {
    color: var(--bad);
    margin: 0;
  }
</style>
