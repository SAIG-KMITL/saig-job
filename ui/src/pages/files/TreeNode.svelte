<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import ChevronDown from '~icons/material-symbols/keyboard-arrow-down';
  import ChevronRight from '~icons/material-symbols/chevron-right';
  import Folder from '~icons/material-symbols/folder-outline';
  import { listDir } from '$lib/api/files';
  import { filesHref, isHiddenName, joinPath } from './paths';
  import TreeNode from './TreeNode.svelte';

  // ============================
  // Config
  // ============================
  const INDENT_PX = 14;
  const BASE_PAD_PX = 8;

  // ============================
  // Types
  // ============================
  interface Props {
    path: string;
    name: string;
    depth: number;
    current: string;
  }

  // ============================
  // State
  // ============================
  let { path, name, depth, current }: Props = $props();
  let expanded = $state(false);
  let children = $state<string[]>([]);

  // ============================
  // Main logic
  // ============================
  async function loadChildren(): Promise<void> {
    try {
      const reply = await listDir(path);
      children = reply.entries
        .filter((entry) => entry.type === 'dir' && !isHiddenName(entry.name))
        .map((entry) => entry.name);
    } catch {
      children = [];
    }
  }

  async function toggle(): Promise<void> {
    expanded = !expanded;
    if (expanded) await loadChildren();
  }
</script>

<li role="none">
  <div class="row" class:active={current === path} style:padding-left="{depth * INDENT_PX + BASE_PAD_PX}px">
    <button
      type="button"
      class="chev"
      aria-label={expanded ? `Collapse ${name}` : `Expand ${name}`}
      aria-expanded={expanded}
      onclick={toggle}
    >
      {#if expanded}<Icon icon={ChevronDown} size={14} />{:else}<Icon icon={ChevronRight} size={14} />{/if}
    </button>
    <a class="name" href="#{filesHref(path)}" aria-current={current === path ? 'page' : undefined}>
      <Icon icon={Folder} size={16} />
      <span class="label">{name}</span>
    </a>
  </div>
  {#if expanded}
    <ul role="group">
      {#each children as child (child)}
        <TreeNode path={joinPath(path, child)} name={child} depth={depth + 1} {current} />
      {/each}
    </ul>
  {/if}
</li>

<style>
  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .row {
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    min-height: 28px;
    border-radius: var(--r-item);
  }
  .row:hover {
    background: var(--brand-wash);
  }
  .row.active {
    background: var(--brand-wash);
    color: var(--brand);
  }
  .chev {
    display: inline-flex;
    border: 0;
    padding: 0;
    background: none;
    color: var(--text-muted);
    border-radius: var(--r-item);
  }
  .chev:focus-visible,
  .name:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .name {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
    flex: 1;
    color: inherit;
    text-decoration: none;
    font-size: var(--fs-sm);
  }
  .label {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
</style>
