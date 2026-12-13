<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import EllipsisVertical from '~icons/material-symbols/more-vert';
  import IconButton from '$lib/components/IconButton.svelte';
  import type { FileEntry } from '$lib/api/files';
  import { formatSize, showEdgeSpaces } from './entries';
  import { iconFor } from './icons';
  import type { RowHandlers } from './rows';

  // ============================
  // Types
  // ============================
  interface Props {
    rows: FileEntry[];
    pathOf: (entry: FileEntry) => string;
    selected: Set<string>;
    dropTarget: string | null;
    handlers: RowHandlers;
  }

  // ============================
  // State
  // ============================
  let { rows, pathOf, selected, dropTarget, handlers }: Props = $props();

  // ============================
  // Helpers
  // ============================
  function openMore(event: MouseEvent, entry: FileEntry): void {
    event.stopPropagation();
    const button = event.currentTarget as HTMLElement;
    handlers.more(entry, button.getBoundingClientRect());
  }
</script>

<ul class="grid">
  {#each rows as entry (entry.name)}
    {@const path = pathOf(entry)}
    <li class="cell">
      <button
        type="button"
        class="card"
        aria-pressed={selected.has(path)}
        data-drop={dropTarget === path}
        draggable="true"
        onclick={(event) => handlers.click(entry, event)}
        ondblclick={() => handlers.open(entry)}
        oncontextmenu={(event) => {
          event.preventDefault();
          handlers.context(entry, event.clientX, event.clientY);
        }}
        ondragstart={(event) => handlers.dragStart(entry, event)}
        ondragover={(event) => handlers.dragOver(entry, event)}
        ondragleave={() => handlers.dragLeave(entry)}
        ondrop={(event) => handlers.drop(entry, event)}
      >
        <Icon icon={iconFor(entry)} size={32} />
        <span class="label" title={entry.name}>{showEdgeSpaces(entry.name)}</span>
        <span class="muted">{entry.type === 'dir' ? 'Folder' : formatSize(entry.size)}</span>
      </button>
      <span class="more">
        <IconButton
          label="More actions for {entry.name}"
          icon={EllipsisVertical}
          size={16}
          onclick={(event) => openMore(event, entry)}
        />
      </span>
    </li>
  {/each}
</ul>

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: var(--sp-3);
    list-style: none;
    margin: 0;
    padding: var(--sp-3);
  }
  .cell {
    position: relative;
    min-width: 0;
  }
  .card {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: var(--sp-1);
    width: 100%;
    min-width: 0;
    box-sizing: border-box;
    padding: var(--sp-3);
    background: var(--panel);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
    color: var(--text);
    font: inherit;
    text-align: left;
    cursor: pointer;
  }
  .card:hover {
    background: var(--brand-wash);
  }
  .card:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .card[aria-pressed='true'] {
    background: var(--brand-wash);
    border-color: var(--brand);
  }
  .card[data-drop='true'] {
    outline: 2px dashed var(--brand);
    outline-offset: -2px;
  }
  .more {
    position: absolute;
    top: var(--sp-2);
    right: var(--sp-2);
  }
  .label {
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: var(--fs-sm);
  }
  .muted {
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
</style>
