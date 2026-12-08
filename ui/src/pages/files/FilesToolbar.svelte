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
  import Breadcrumbs from '$lib/components/Breadcrumbs.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Input from '$lib/components/Input.svelte';
  import type { Crumb } from '$lib/types';
  import type { FilesModel } from './model.svelte';
  import { crumbsFor, filesHref } from './paths';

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

  // ============================
  // Helpers
  // ============================
  const crumbItems = $derived<Crumb[]>(
    crumbsFor(model.path).map((crumb) => ({ label: crumb.label, href: `#${filesHref(crumb.path)}` })),
  );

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
  <div class="crumbs" role="presentation" onclick={onCrumbsClick} {ondragover} {ondrop}>
    {#if editing}
      <div class="path-edit" role="presentation" onkeydown={onPathKey}>
        <Input bind:value={draft} mono autofocus width="100%" />
      </div>
    {:else}
      <div class="path-trail">
        <Breadcrumbs items={crumbItems.length ? crumbItems : [{ label: '/' }]} />
      </div>
      <IconButton label="Edit path" icon={Pencil} size={14} onclick={startEdit} />
    {/if}
  </div>

  <div class="actions">
    <IconButton label="Up" icon={ArrowUp} onclick={() => model.up()} />
    <IconButton label="Refresh" icon={RefreshCw} onclick={() => model.refresh()} />
    <IconButton label="New folder" icon={FolderPlus} onclick={() => model.newFolder()} />
    <IconButton label="New file" icon={FilePlus} onclick={() => model.newFile()} />
    <IconButton label="Upload files" icon={Upload} onclick={() => onupload('files')} />
    <IconButton label="Upload folder" icon={FolderUp} onclick={() => onupload('folder')} />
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
    <div class="search">
      <Input bind:value={model.query} type="search" placeholder="Filter" width="220px" />
    </div>
  </div>
</div>

<style>
  .toolbar {
    display: flex;
    flex-wrap: nowrap;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-2);
    height: 44px;
    padding: 0 var(--sp-3);
    border-bottom: 1px solid var(--brand-line);
  }
  .crumbs {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
    flex: 1 1 auto;
    overflow: hidden;
  }
  .path-trail {
    flex: 1 1 auto;
    min-width: 0;
  }
  .path-trail :global(.crumbs) {
    width: 100%;
  }
  .path-edit {
    flex: 1;
    min-width: 0;
  }
  .actions {
    display: flex;
    flex: none;
    align-items: center;
    gap: var(--sp-1);
  }
  .search {
    margin-left: var(--sp-2);
  }
  .search :global(.input) {
    height: 36px;
    border-radius: var(--r-pill);
  }
</style>
