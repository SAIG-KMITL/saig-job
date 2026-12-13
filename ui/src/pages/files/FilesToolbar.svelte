<script lang="ts">
  import ArrowUp from '~icons/material-symbols/arrow-upward';
  import PlacesIcon from '~icons/material-symbols/left-panel-open-outline';
  import Search from '~icons/material-symbols/search';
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
  import Button from '$lib/components/Button.svelte';
  import type { Crumb } from '$lib/api/types';
  import type { FilesModel } from './model.svelte';
  import { fitsFilter } from './layout';
  import { hiddenLabels, trailCrumbs, trailParts } from './trail';

  // ============================
  // Types
  // ============================
  interface Props {
    model: FilesModel;
    compact: boolean;
    onupload: (kind: 'files' | 'folder') => void;
    ontoggleplaces: () => void;
    ondragover: (event: DragEvent) => void;
    ondrop: (event: DragEvent) => void;
  }

  // ============================
  // State
  // ============================
  let { model, compact, onupload, ontoggleplaces, ondragover, ondrop }: Props = $props();
  let editing = $state(false);
  let draft = $state('');
  let trailWidth = $state(0);
  let fullWidth = $state(0);
  let rowWidth = $state(0);
  let actionsRow = $state<HTMLElement | undefined>();
  let filterFits = $state(true);
  let filterOpen = $state(false);

  // ============================
  // Helpers
  // ============================
  const fullTrail = $derived<Crumb[]>(trailCrumbs(model.path));
  const overflows = $derived(fullWidth > trailWidth);
  const shownTrail = $derived(overflows ? trailParts(fullTrail) : fullTrail);
  const moreTitle = $derived(`Full path: ${model.path}`);
  const hiddenNames = $derived(hiddenLabels(fullTrail));

  $effect(() => {
    rowWidth;
    filterFits = measureFilterFits(actionsRow);
  });

  function measureFilterFits(row: HTMLElement | undefined): boolean {
    if (!row) return true;
    const style = getComputedStyle(row);
    const others = [...row.children].filter((child) => !child.classList.contains('search'));
    const gap = parseFloat(style.columnGap) || 0;
    const used = others.reduce((sum, child) => sum + (child as HTMLElement).offsetWidth + gap, 0);
    const padding = parseFloat(style.paddingLeft) + parseFloat(style.paddingRight);
    return fitsFilter(row.clientWidth - padding, used);
  }

  function onFilterFocusOut(event: FocusEvent): void {
    const wrap = event.currentTarget as HTMLElement;
    if (!wrap.contains(event.relatedTarget as Node | null)) filterOpen = false;
  }

  function onFilterKey(event: KeyboardEvent): void {
    if (event.key === 'Escape') filterOpen = false;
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

  <div class="actions-row" bind:this={actionsRow} bind:clientWidth={rowWidth}>
    {#if compact}
      <Button size="sm" variant="ghost" onclick={ontoggleplaces}>
        <PlacesIcon width="16" height="16" aria-hidden="true" />Places
      </Button>
    {/if}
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
    {#if filterFits}
      <div class="search">
        <Input bind:value={model.query} type="search" placeholder="Filter" width="220px" />
      </div>
    {:else}
      <div class="search" onfocusout={onFilterFocusOut} onkeydown={onFilterKey} role="presentation">
        <IconButton label="Filter" icon={Search} onclick={() => (filterOpen = true)} />
        {#if filterOpen}
          <div class="filter-pop">
            <Input bind:value={model.query} type="search" placeholder="Filter" autofocus width="100%" />
          </div>
        {/if}
      </div>
    {/if}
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
    border-radius: var(--r-item);
  }
  a.seg {
    cursor: pointer;
  }
  a.seg:hover {
    color: var(--text);
    text-decoration: underline;
  }
  a.seg:focus-visible {
    outline: none;
    box-shadow: 0 0 0 2px var(--brand-subtle);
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
  .path-edit :global(.input) {
    height: 30px;
  }
  .actions-row {
    position: relative;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-1);
    min-height: 40px;
    padding: var(--sp-1) var(--sp-3);
  }
  .filter-pop {
    position: absolute;
    top: 4px;
    right: var(--sp-3);
    left: var(--sp-3);
    z-index: 5;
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
    height: 32px;
    border-radius: var(--r-pill);
  }
</style>
