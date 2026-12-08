<script lang="ts">
  import CirclePlus from '~icons/material-symbols/add-circle-outline';
  import X from '~icons/material-symbols/close';
  import IconButton from '$lib/components/IconButton.svelte';
  import type { ShellSession } from '$lib/terminals';

  // ============================
  // Config
  // ============================

  const KEY_COMMIT = 'Enter';
  const KEY_CANCEL = 'Escape';

  interface Props {
    sessions: ShellSession[];
    activeId: number | null;
    onselect: (id: number) => void;
    onclose: (id: number) => void;
    onrename: (id: number, title: string) => void;
    onadd: () => void;
  }

  const MIDDLE_BUTTON = 1;

  let { sessions, activeId, onselect, onclose, onrename, onadd }: Props = $props();

  // ============================
  // State
  // ============================

  let editingId = $state<number | null>(null);
  let draft = $state('');

  // ============================
  // Helpers
  // ============================

  function startRename(session: ShellSession): void {
    editingId = session.id;
    draft = session.title;
  }

  function commitRename(): void {
    if (editingId !== null) onrename(editingId, draft);
    editingId = null;
  }

  function onInputKey(event: KeyboardEvent): void {
    if (event.key === KEY_COMMIT) commitRename();
    if (event.key === KEY_CANCEL) editingId = null;
  }

  function focusInput(node: HTMLInputElement): void {
    node.focus();
    node.select();
  }
</script>

<div class="strip" role="tablist">
  {#each sessions as session (session.id)}
    <div
      class="tab"
      class:active={session.id === activeId}
      role="tab"
      aria-selected={session.id === activeId}
      tabindex="0"
      onkeydown={(event) => event.key === 'Enter' && onselect(session.id)}
      onmousedown={(event) => event.button === MIDDLE_BUTTON && event.preventDefault()}
      onauxclick={(event) => event.button === MIDDLE_BUTTON && onclose(session.id)}
    >
      {#if editingId === session.id}
        <input
          class="rename"
          bind:value={draft}
          use:focusInput
          onblur={commitRename}
          onkeydown={onInputKey}
          aria-label="Shell name"
        />
      {:else}
        <button class="name" onclick={() => onselect(session.id)} ondblclick={() => startRename(session)}>
          {session.title}
        </button>
      {/if}
      <IconButton label={`Close ${session.title}`} icon={X} size={14} onclick={() => onclose(session.id)} />
    </div>
  {/each}
  <IconButton label="New shell" icon={CirclePlus} size={16} onclick={onadd} />
</div>

<style>
  .strip {
    display: flex;
    align-items: stretch;
    gap: var(--sp-1);
    height: 32px;
    padding: 0 var(--sp-2);
    background: var(--panel);
    border-bottom: 1px solid var(--brand-line);
    overflow-x: auto;
  }
  .tab {
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    padding: 0 var(--sp-1) 0 var(--sp-3);
    color: var(--text-muted);
    border-bottom: 2px solid transparent;
  }
  .tab.active {
    color: var(--text);
    border-bottom-color: var(--brand);
  }
  .tab:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .name {
    border: 0;
    background: none;
    color: inherit;
    font: inherit;
    font-size: var(--fs-sm);
    cursor: pointer;
    padding: 0;
    white-space: nowrap;
  }
  .rename {
    width: 120px;
    font: inherit;
    font-size: var(--fs-sm);
    background: var(--brand-wash);
    color: var(--text);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-item);
    padding: 0 var(--sp-1);
  }
</style>
