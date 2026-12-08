<script lang="ts">
  import ArrowUp from '~icons/material-symbols/arrow-upward';
  import Eye from '~icons/material-symbols/visibility-outline';
  import EyeOff from '~icons/material-symbols/visibility-off-outline';
  import FilePlus from '~icons/material-symbols/note-add-outline';
  import FolderPlus from '~icons/material-symbols/create-new-folder-outline';
  import FolderUp from '~icons/material-symbols/drive-folder-upload-outline';
  import LayoutGrid from '~icons/material-symbols/grid-view-outline';
  import LayoutList from '~icons/material-symbols/view-list-outline';
  import Pencil from '~icons/material-symbols/edit-outline';
  import RefreshCw from '~icons/material-symbols/refresh';
  import Upload from '~icons/material-symbols/upload';
  import IconButton from '$lib/components/IconButton.svelte';
  import Input from '$lib/components/Input.svelte';
  import type { Crumb } from '$lib/types';
  import type { FilesModel } from './model.svelte';
  import { crumbsFor, filesHref } from './paths';
  import { hiddenLabels, trailParts } from './trail';

  // ============================
  // Config
  // ============================
  const ROOT_CRUMB: Crumb = { label: '/' };

  // ============================
  // Types
  // ============================
  interface Props {
    model: FilesModel;
    onupload: (kind: 'files' | 'folder') => void;
    ondragover: (event: DragEvent) => void;
    ondrop: (event: DragEvent) => void;
  }

  // ============================
  // State
  // ============================
  let { model, onupload, ondragover, ondrop }: Props = $props();
  let editing = $state(false);
  let draft = $state('');
  let trailWidth = $state(0);
  let fullWidth = $state(0);

  // ============================
  // Helpers
  // ============================
  const fullTrail = $derived<Crumb[]>(trailFor(model.path));
  const overflows = $derived(fullWidth > trailWidth);
  const shownTrail = $derived(overflows ? trailParts(fullTrail) : fullTrail);
  const moreTitle = $derived(`Full path: ${model.path}`);
  const hiddenNames = $derived(hiddenLabels(fullTrail));

  function trailFor(path: string): Crumb[] {
    const items = crumbsFor(path).map((crumb) => ({ label: crumb.label, href: `#${filesHref(crumb.path)}` }));
    return items.length > 0 ? items : [ROOT_CRUMB];
  }

  function startEdit(): void {
    draft = model.path;
    editing = true;
  }

  function submitPath(): void {
    editing = false;
    void model.goto(draft.trim() || model.path);
  }

  function onCrumbsClick(event: MouseEvent): void {
    if (!(event.target as Element).closest('a')) startEdit();
  }

  function onPathKey(event: KeyboardEvent): void {
    if (event.key === 'Enter') submitPath();
    if (event.key === 'Escape') editing = false;
  }
</script>

<div class="toolbar">
  <div class="path-row">
    {#if editing}
      <div class="path-edit" role="presentation" onkeydown={onPathKey}>
        <Input bind:value={draft} mono autofocus width="100%" />
      </div>
    {:else}
      <div
        class="crumbs"
        role="presentation"
        onclick={onCrumbsClick}
        {ondragover}
        {ondrop}
        bind:clientWidth={trailWidth}
      >
        <nav class="trail" aria-label="Path">
          {@render trail(shownTrail)}
        </nav>
        <div class="trail measure" aria-hidden="true" bind:clientWidth={fullWidth}>
          {@render trail(fullTrail)}
        </div>
      </div>
      <IconButton label="Edit path" icon={Pencil} size={14} onclick={startEdit} />
    {/if}
  </div>

  <div class="actions-row">
    <div class="group">
      <IconButton label="Up" icon={ArrowUp} onclick={() => model.up()} />
      <IconButton label="Refresh" icon={RefreshCw} onclick={() => model.refresh()} />
      <IconButton label="New folder" icon={FolderPlus} onclick={() => model.newFolder()} />
      <IconButton label="New file" icon={FilePlus} onclick={() => model.newFile()} />
      <IconButton label="Upload files" icon={Upload} onclick={() => onupload('files')} />
      <IconButton label="Upload folder" icon={FolderUp} onclick={() => onupload('folder')} />
    </div>
    <span class="divider" aria-hidden="true"></span>
    <div class="group">
      <IconButton
        label="List view"
        icon={LayoutList}
        active={model.view === 'list'}
        onclick={() => model.setView('list')}
      />
      <IconButton
        label="Grid view"
        icon={LayoutGrid}
        active={model.view === 'grid'}
        onclick={() => model.setView('grid')}
      />
      <IconButton
        label={model.showHidden ? 'Hide hidden files' : 'Show hidden files'}
        icon={model.showHidden ? Eye : EyeOff}
        active={model.showHidden}
        onclick={() => model.toggleHidden()}
      />
    </div>
    <div class="search">
      <Input bind:value={model.query} type="search" placeholder="Filter" width="220px" />
    </div>
  </div>
</div>

{#snippet trail(parts: (Crumb | null)[])}
  {#each parts as part, i (i)}
    {#if i > 0}<span class="sep" aria-hidden="true">/</span>{/if}
    {#if part === null}
      <button class="more" type="button" title={moreTitle} aria-label="Show full path, hidden: {hiddenNames}">…</button>
    {:else if part.href && i < parts.length - 1}
      <a class="seg" href={part.href}>{part.label}</a>
    {:else}
      <span class="seg current" aria-current={i === parts.length - 1 ? 'page' : undefined}>{part.label}</span>
    {/if}
  {/each}
{/snippet}

<style>
  .toolbar {
    display: flex;
    flex-direction: column;
    border-bottom: 1px solid var(--brand-line);
  }
  .path-row {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    height: 36px;
    min-width: 0;
    padding: 0 var(--sp-3);
  }
  .crumbs {
    position: relative;
    display: flex;
    align-items: center;
    flex: 1 1 auto;
    min-width: 0;
    overflow: hidden;
  }
  .trail {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
    overflow: hidden;
    white-space: nowrap;
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .measure {
    position: absolute;
    left: 0;
    top: 0;
    width: max-content;
    visibility: hidden;
    pointer-events: none;
  }
  .seg {
    color: inherit;
    text-decoration: none;
  }
  a.seg:hover {
    color: var(--text);
  }
  .current {
    color: var(--text);
  }
  .sep {
    color: var(--text-muted);
  }
  .more {
    padding: 0 var(--sp-1);
    border-radius: var(--r-item);
    color: var(--text-muted);
    font: inherit;
    cursor: pointer;
  }
  .more:hover {
    color: var(--text);
    background: var(--brand-wash);
  }
  .path-edit {
    flex: 1;
    min-width: 0;
  }
  .actions-row {
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    height: 40px;
    padding: 0 var(--sp-3);
  }
  .group {
    display: flex;
    align-items: center;
    gap: var(--sp-1);
  }
  .divider {
    width: 1px;
    height: 20px;
    margin: 0 var(--sp-2);
    background: var(--brand-line);
  }
  .search {
    margin-left: auto;
  }
  .search :global(.input) {
    height: 36px;
    border-radius: var(--r-pill);
  }
</style>
