<script lang="ts">
  import { untrack } from 'svelte';
  import Clipboard from '~icons/material-symbols/content-paste';
  import Copy from '~icons/material-symbols/content-copy-outline';
  import Download from '~icons/material-symbols/download';
  import FileText from '~icons/material-symbols/description-outline';
  import FolderOpen from '~icons/material-symbols/folder-open-outline';
  import Pencil from '~icons/material-symbols/edit-outline';
  import Plus from '~icons/material-symbols/add';
  import Scissors from '~icons/material-symbols/content-cut';
  import Terminal from '~icons/material-symbols/terminal';
  import Trash2 from '~icons/material-symbols/delete-outline';
  import Button from '$lib/components/Button.svelte';
  import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import type { FileEntry } from '$lib/filesApi';
  import { appConfig } from '$lib/stores/session.svelte';
  import { navigate } from '$lib/stores/route.svelte';
  import { toast } from '$lib/stores/toasts.svelte';
  import type { MenuItem, PageProps } from '$lib/types';
  import { actionForKey, type FileAction } from './files/keys';
  import { FilesModel, errorText } from './files/model.svelte';
  import {
    DRAG_MIME,
    decodeDragPaths,
    encodeDragPaths,
    isExternalDrag,
    isInternalDrag,
    pathFromHref,
  } from './files/transfer';
  import { readDropped, treeFromFileList, type DroppedTree } from './files/dropEntries';
  import { submitHref, terminalHref } from './files/actions';
  import { extName, isInside, pathFromParam, parentPath } from './files/paths';
  import { hiddenColumnsFor, isCompactLayout } from './files/layout';
  import { triggerDownload } from './files/download';
  import type { RowHandlers } from './files/rows';
  import { uploadQueue, uploads } from './files/uploadStore.svelte';
  import ChangedPrompt from './files/ChangedPrompt.svelte';
  import ConflictPrompt from './files/ConflictPrompt.svelte';
  import ContextMenu from './files/ContextMenu.svelte';
  import EditorPane from './files/EditorPane.svelte';
  import FileGrid from './files/FileGrid.svelte';
  import FileList from './files/FileList.svelte';
  import FilesSidebar from './files/FilesSidebar.svelte';
  import FilesToolbar from './files/FilesToolbar.svelte';
  import NamePrompt from './files/NamePrompt.svelte';
  import UploadsPanel from './files/UploadsPanel.svelte';

  // ============================
  // Config
  // ============================
  const TYPING_TAGS = ['INPUT', 'TEXTAREA', 'SELECT'];
  const PLAIN_MODS = { ctrl: false, shift: false };
  const FOLDER_PICKER: Record<string, string> = { webkitdirectory: '' };
  const DROP_EFFECT_COPY = 'copy';
  const DROP_EFFECT_MOVE = 'move';

  // ============================
  // Types
  // ============================
  interface MenuState {
    x: number;
    y: number;
    items: MenuItem[];
  }

  // ============================
  // State
  // ============================
  let props: PageProps = $props();
  const config = appConfig();
  const model = new FilesModel(config.home, config.jobs_root);
  let mainPane = $state<HTMLElement | undefined>();
  let rootWidth = $state(0);
  let placesOpen = $state(false);
  const compact = $derived(isCompactLayout(rootWidth));
  const hiddenColumns = $derived(hiddenColumnsFor(rootWidth));
  let dropTarget = $state<string | null>(null);
  let overlay = $state(false);
  let menu = $state<MenuState | null>(null);
  let fileInput: HTMLInputElement | undefined = $state();
  let folderInput: HTMLInputElement | undefined = $state();
  let dragging: string[] = [];
  let dragDepth = 0;

  // ============================
  // Helpers
  // ============================
  function isTyping(target: EventTarget | null): boolean {
    if (!(target instanceof HTMLElement)) return false;
    if (target instanceof HTMLInputElement && (target.type === 'checkbox' || target.type === 'radio')) return false;
    return target.isContentEditable || TYPING_TAGS.includes(target.tagName);
  }

  function typesOf(data: DataTransfer | null): string[] {
    return Array.from(data?.types ?? []);
  }

  function canDropOn(types: string[], targetPath: string): boolean {
    if (isInternalDrag(types)) return !dragging.some((src) => isInside(targetPath, src));
    return isExternalDrag(types);
  }

  function setEffect(data: DataTransfer | null, types: string[]): void {
    if (data) data.dropEffect = isInternalDrag(types) ? DROP_EFFECT_MOVE : DROP_EFFECT_COPY;
  }

  function entryAt(path: string): FileEntry | null {
    return model.visible.find((entry) => model.pathOf(entry) === path) ?? null;
  }

  function crumbPath(event: DragEvent): string | null {
    const link = (event.target as Element | null)?.closest('a');
    const href = link?.getAttribute('href');
    return href ? pathFromHref(href) : null;
  }

  async function uploadFrom(data: DataTransfer | null, dir: string): Promise<void> {
    if (!data) return;
    const tree: DroppedTree = await readDropped(data);
    await model.uploadTree(tree, dir);
  }

  function openMenu(entry: FileEntry, x: number, y: number): void {
    const path = model.pathOf(entry);
    if (!model.selection.selected.has(path)) model.click(entry, PLAIN_MODS);
    menu = { x, y, items: menuFor(entry) };
  }

  function copyPathText(path: string): void {
    void navigator.clipboard?.writeText(path);
    toast('Path copied', 'info');
  }

  function menuFor(entry: FileEntry): MenuItem[] {
    const path = model.pathOf(entry);
    const isDir = entry.type === 'dir';
    const single = model.selectedPaths.length <= 1;
    const items: MenuItem[] = [{ label: 'Open', icon: FolderOpen, onselect: () => void model.open(entry) }];
    if (!isDir) items.push({ label: 'Edit', icon: FileText, onselect: () => void editFile(path) });
    items.push({
      label: 'Download',
      icon: Download,
      dividerBefore: true,
      onselect: () => triggerDownload(path, isDir ? `${entry.name}.zip` : entry.name),
    });
    if (single) items.push({ label: 'Rename', icon: Pencil, hint: 'F2', onselect: () => model.rename(path) });
    items.push({ label: 'Copy', icon: Copy, hint: 'Ctrl+C', onselect: () => model.copySelection('copy') });
    items.push({ label: 'Move', icon: Scissors, hint: 'Ctrl+X', onselect: () => model.copySelection('cut') });
    items.push({
      label: 'Delete',
      icon: Trash2,
      hint: 'Del',
      danger: true,
      onselect: () => model.confirmDelete(model.selectedPaths),
    });
    items.push({ label: 'Copy path', icon: Clipboard, dividerBefore: true, onselect: () => copyPathText(path) });
    const ext = extName(entry.name);
    const submit = isDir ? null : submitHref(path, ext, model.path);
    if (submit !== null)
      items.push({
        label: 'Create job',
        icon: Plus,
        accent: true,
        dividerBefore: true,
        onselect: () => navigate(submit),
      });
    const terminalDir = isDir ? path : model.path;
    items.push({ label: 'Open terminal here', icon: Terminal, onselect: () => navigate(terminalHref(terminalDir)) });
    return items;
  }

  async function editFile(path: string): Promise<void> {
    await model.openFile(path);
    const tab = model.tabs.find((item) => item.path === path);
    if (tab?.kind === 'markdown') model.setTabMode(path, 'edit');
  }

  function runOpen(): void {
    const anchor = model.selection.anchor;
    const entry = anchor === null ? null : entryAt(anchor);
    if (entry) void model.open(entry);
  }

  function runAction(action: FileAction): void {
    switch (action) {
      case 'open':
        return runOpen();
      case 'up':
        return void model.up();
      case 'delete':
        return model.confirmDelete(model.selectedPaths);
      case 'rename':
        return renameSelected();
      case 'copy':
        return model.copySelection('copy');
      case 'cut':
        return model.copySelection('cut');
      case 'paste':
        return void model.paste();
      case 'selectAll':
        return model.selectEverything();
      case 'next':
        return model.step(1, false);
      case 'prev':
        return model.step(-1, false);
      case 'extendNext':
        return model.step(1, true);
      case 'extendPrev':
        return model.step(-1, true);
      case 'first':
        return model.edgeStep(false);
      case 'last':
        return model.edgeStep(true);
      case 'clear':
        return model.clearSelection();
      case 'save':
        return saveActive();
    }
  }

  function renameSelected(): void {
    if (model.selectedPaths.length === 1) model.rename(model.selectedPaths[0]);
  }

  function saveActive(): void {
    const tab = model.activeEditor;
    if (tab) void model.saveTab(tab.path);
  }

  function openPicker(kind: 'files' | 'folder'): void {
    (kind === 'files' ? fileInput : folderInput)?.click();
  }

  function onPicked(event: Event): void {
    const input = event.currentTarget as HTMLInputElement;
    const picked = Array.from(input.files ?? []);
    input.value = '';
    if (picked.length > 0) void model.uploadTree(treeFromFileList(picked), model.path);
  }

  // ============================
  // Drag and drop
  // ============================
  function startDrag(entry: FileEntry, event: DragEvent): void {
    const path = model.pathOf(entry);
    if (!model.selection.selected.has(path)) model.click(entry, PLAIN_MODS);
    dragging = model.selectedPaths;
    if (!event.dataTransfer) return;
    event.dataTransfer.setData(DRAG_MIME, encodeDragPaths(dragging));
    event.dataTransfer.effectAllowed = 'copyMove';
  }

  function rowDropTarget(entry: FileEntry, types: string[]): string | null {
    if (entry.type === 'dir') return canDropOn(types, model.pathOf(entry)) ? model.pathOf(entry) : null;
    return isExternalDrag(types) ? model.path : null;
  }

  function overRow(entry: FileEntry, event: DragEvent): void {
    const types = typesOf(event.dataTransfer);
    const target = rowDropTarget(entry, types);
    if (target === null) return;
    event.preventDefault();
    dropTarget = entry.type === 'dir' ? target : null;
    setEffect(event.dataTransfer, types);
  }

  function dropOnRow(entry: FileEntry, event: DragEvent): void {
    dropTarget = null;
    const types = typesOf(event.dataTransfer);
    const target = rowDropTarget(entry, types);
    if (target === null) return;
    event.preventDefault();
    event.stopPropagation();
    if (isInternalDrag(types)) return void model.moveInto(dragging, target);
    void uploadFrom(event.dataTransfer, target);
  }

  function onPaneDragEnter(event: DragEvent): void {
    if (!isExternalDrag(typesOf(event.dataTransfer))) return;
    event.preventDefault();
    dragDepth++;
    overlay = true;
  }

  function onPaneDragLeave(event: DragEvent): void {
    if (!isExternalDrag(typesOf(event.dataTransfer))) return;
    dragDepth = Math.max(0, dragDepth - 1);
    if (dragDepth === 0) overlay = false;
  }

  function onPaneDragOver(event: DragEvent): void {
    const types = typesOf(event.dataTransfer);
    if (!isExternalDrag(types)) return;
    event.preventDefault();
    setEffect(event.dataTransfer, types);
  }

  function onPaneDrop(event: DragEvent): void {
    dragDepth = 0;
    overlay = false;
    if (!isExternalDrag(typesOf(event.dataTransfer))) return;
    event.preventDefault();
    void uploadFrom(event.dataTransfer, model.path);
  }

  function onCrumbOver(event: DragEvent): void {
    const path = crumbPath(event);
    const types = typesOf(event.dataTransfer);
    if (path === null || !canDropOn(types, path)) return;
    event.preventDefault();
    dropTarget = path;
    setEffect(event.dataTransfer, types);
  }

  function onCrumbDrop(event: DragEvent): void {
    const path = crumbPath(event);
    dropTarget = null;
    if (path === null) return;
    const types = typesOf(event.dataTransfer);
    if (!canDropOn(types, path)) return;
    event.preventDefault();
    if (isInternalDrag(types)) return void model.moveInto(dragging, path);
    void uploadFrom(event.dataTransfer, path);
  }

  // ============================
  // Wiring
  // ============================
  const handlers: RowHandlers = {
    click: (entry, event) => model.click(entry, { ctrl: event.ctrlKey || event.metaKey, shift: event.shiftKey }),
    open: (entry) => void model.open(entry),
    context: (entry, x, y) => openMenu(entry, x, y),
    more: (entry, rect) => openMenu(entry, rect.left, rect.bottom),
    dragStart: startDrag,
    dragOver: overRow,
    dragLeave: (entry) => {
      if (dropTarget === model.pathOf(entry)) dropTarget = null;
    },
    drop: dropOnRow,
    toggle: (entry) => model.click(entry, { ctrl: true, shift: false }),
    selectAll: () => model.selectEverything(),
    clear: () => model.clearSelection(),
  };

  function onKeydown(event: KeyboardEvent): void {
    if (isTyping(event.target)) return;
    const action = actionForKey({ key: event.key, ctrl: event.ctrlKey || event.metaKey, shift: event.shiftKey });
    if (action === null) return;
    const inPane = mainPane?.contains(document.activeElement) ?? false;
    if (!inPane && !event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    runAction(action);
  }

  function onContentClick(event: MouseEvent): void {
    if (event.target === event.currentTarget) model.clearSelection();
  }

  $effect(() => {
    const target = pathFromParam(props.params.path, model.home);
    untrack(() => void model.goto(target));
  });

  $effect(() => {
    model.path;
    placesOpen = false;
  });
</script>

<svelte:window onkeydown={onKeydown} />

<div
  class="files"
  class:split={model.tabs.length > 0}
  class:compact
  class:places-open={placesOpen}
  bind:clientWidth={rootWidth}
>
  <FilesSidebar {model} />

  <section
    class="main"
    aria-label="Files"
    bind:this={mainPane}
    ondragenter={onPaneDragEnter}
    ondragleave={onPaneDragLeave}
    ondragover={onPaneDragOver}
    ondrop={onPaneDrop}
  >
    <FilesToolbar
      {model}
      {compact}
      onupload={openPicker}
      ontoggleplaces={() => (placesOpen = !placesOpen)}
      ondragover={onCrumbOver}
      ondrop={onCrumbDrop}
    />

    <div class="content" role="presentation" onclick={onContentClick}>
      {#if model.listError}
        <EmptyState title="This folder cannot be opened" text={model.listError}>
          {#snippet action()}
            <Button variant="secondary" onclick={() => model.up()}>Go up</Button>
          {/snippet}
        </EmptyState>
      {:else if model.entries.length === 0 && !model.loading}
        <EmptyState title="Empty folder" text="Drop files here or upload them.">
          {#snippet action()}
            <Button variant="primary" onclick={() => openPicker('files')}>Upload</Button>
          {/snippet}
        </EmptyState>
      {:else if model.visible.length === 0}
        <EmptyState title="No matches" text="Nothing in this folder matches the filter." />
      {:else if model.view === 'list'}
        <FileList
          rows={model.visible}
          pathOf={(entry) => model.pathOf(entry)}
          selected={model.selection.selected}
          {dropTarget}
          {handlers}
          {hiddenColumns}
        />
      {:else}
        <FileGrid
          rows={model.visible}
          pathOf={(entry) => model.pathOf(entry)}
          selected={model.selection.selected}
          {dropTarget}
          {handlers}
        />
      {/if}
    </div>

    <input bind:this={fileInput} type="file" multiple hidden onchange={onPicked} />
    <input bind:this={folderInput} type="file" hidden {...FOLDER_PICKER} onchange={onPicked} />

    {#if overlay}
      <div class="overlay">Drop to upload to {model.path}</div>
    {/if}
  </section>

  {#if model.tabs.length > 0}
    <EditorPane {model} />
  {/if}
</div>

<NamePrompt request={model.prompt} onclose={() => (model.prompt = null)} />
<ConflictPrompt request={model.conflict} />
<ChangedPrompt request={model.changed} onclose={() => (model.changed = null)} />
<ConfirmDialog
  open={model.confirm !== null}
  title={model.confirm?.title ?? ''}
  message={model.confirm?.message ?? ''}
  confirmLabel={model.confirm?.confirmLabel ?? 'Confirm'}
  danger={model.confirm?.danger ?? false}
  onconfirm={() => void model.confirm?.run()}
  oncancel={() => (model.confirm = null)}
/>
<UploadsPanel
  rows={uploads.rows}
  oncancel={(id) => uploadQueue.cancel(id)}
  onretry={(id) => uploadQueue.retry(id)}
  onclear={() => uploadQueue.clearFinished()}
/>
{#if menu}
  <ContextMenu x={menu.x} y={menu.y} items={menu.items} onclose={() => (menu = null)} />
{/if}

<style>
  .files {
    display: grid;
    grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
    flex: 1;
    min-height: 0;
    background: var(--panel);
  }
  .files {
    position: relative;
  }
  .files.split {
    grid-template-columns: var(--sidebar-w) minmax(0, 1fr) minmax(0, 1fr);
  }
  .files.compact {
    grid-template-columns: minmax(0, 1fr);
  }
  .files.compact.split {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  }
  .files.compact :global(.side) {
    display: none;
    position: absolute;
    top: 0;
    bottom: 0;
    left: 0;
    z-index: 60;
    width: var(--sidebar-w);
    background: var(--panel);
    border-right: 1px solid var(--line-grey);
    box-shadow: 0 8px 24px rgb(0 0 0 / 0.08);
  }
  .files.compact.places-open :global(.side) {
    display: flex;
  }
  .main {
    position: relative;
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    outline: none;
  }
  .main:focus-visible {
    box-shadow: inset 0 0 0 3px var(--brand-subtle);
  }
  .content {
    flex: 1;
    min-height: 0;
    overflow: auto;
  }
  .overlay {
    position: absolute;
    inset: var(--sp-3);
    z-index: 40;
    display: flex;
    align-items: center;
    justify-content: center;
    border: 2px dashed var(--brand);
    border-radius: var(--r-input);
    background: var(--brand-wash);
    color: var(--brand);
    font-weight: 600;
    pointer-events: none;
  }
  @media (max-width: 767px) {
    .files.split {
      grid-template-columns: minmax(0, 1fr);
      grid-template-rows: auto minmax(0, 1fr);
    }
    .files.split .main {
      display: none;
    }
    .files.split :global(.pane) {
      border-left: 0;
    }
  }
</style>
