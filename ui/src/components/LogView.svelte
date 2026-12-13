<script lang="ts">
  import Icon from './Icon.svelte';
  import { tick } from 'svelte';
  import ArrowDown from '~icons/material-symbols/arrow-downward';
  import Download from '~icons/material-symbols/download';
  import WrapText from '~icons/material-symbols/wrap-text';
  import { parseAnsi, splitMatches, stripAnsi } from '$lib/utils/ansi';
  import { downloadName, isNearBottom } from '$lib/utils/logView';
  import Button from './Button.svelte';
  import Input from './Input.svelte';
  import type { StatusTone } from '$lib/utils/status';

  interface Props {
    text: string;
    filename: string;
    endText?: string;
    endTone?: StatusTone;
    empty?: string;
  }

  let { text, filename, endText = '', endTone = 'idle', empty = '' }: Props = $props();

  // ============================
  // State
  // ============================

  let wrap = $state(false);
  let query = $state('');
  let follow = $state(true);
  let root = $state<HTMLDivElement | undefined>();
  let viewport = $state<HTMLDivElement | undefined>();

  // ============================
  // Helpers
  // ============================

  const rows = $derived(parseAnsi(text).map((line) => splitMatches(line, query)));
  const matchCount = $derived(rows.reduce((sum, row) => sum + row.filter((piece) => piece.match).length, 0));

  async function scrollToBottom(): Promise<void> {
    await tick();
    if (viewport) viewport.scrollTop = viewport.scrollHeight;
  }

  function onScroll(): void {
    if (viewport) follow = isNearBottom(viewport);
  }

  function jumpToBottom(): void {
    follow = true;
    void scrollToBottom();
  }

  function download(): void {
    const url = URL.createObjectURL(new Blob([stripAnsi(text)], { type: 'text/plain' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = downloadName(filename);
    link.click();
    URL.revokeObjectURL(url);
  }

  function focusSearch(): void {
    const input = root?.querySelector<HTMLInputElement>('input[type="search"]');
    input?.focus();
    input?.select();
  }

  function onKeydown(event: KeyboardEvent): void {
    if (!root?.contains(document.activeElement)) return;
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'f') {
      event.preventDefault();
      focusSearch();
    }
  }

  // ============================
  // Effects
  // ============================

  $effect(() => {
    void text;
    if (follow) void scrollToBottom();
  });
</script>

<svelte:window onkeydown={onKeydown} />

<div class="log" bind:this={root} role="region" aria-label="Log output" tabindex="-1">
  <div class="toolbar">
    <div class="search">
      <Input type="search" placeholder="Find in log" bind:value={query} width="240px" mono />
      {#if query !== ''}<span class="count">{matchCount} found</span>{/if}
    </div>
    <div class="actions">
      <Button size="sm" variant={wrap ? 'primary' : 'secondary'} onclick={() => (wrap = !wrap)}>
        <Icon icon={WrapText} size={14} /> Wrap
      </Button>
      <Button size="sm" onclick={download}>
        <Icon icon={Download} size={14} /> Download
      </Button>
    </div>
  </div>

  <div class="viewport" bind:this={viewport} onscroll={onScroll}>
    {#if text === '' && empty !== ''}<p class="empty">{empty}</p>{/if}
    <div class="lines" class:wrap>
      {#each rows as row, index (index)}
        <div class="line">
          {#each row as piece, pieceIndex (pieceIndex)}<span
              class:hit={piece.match}
              style:color={piece.style.fg}
              style:background-color={piece.style.bg}
              class:bold={piece.style.bold}
              class:dim={piece.style.dim}
              class:italic={piece.style.italic}
              class:underline={piece.style.underline}
            >
              {piece.text}
            </span>{:else}&nbsp;{/each}
        </div>
      {/each}
      {#if endText !== ''}<div class="end {endTone}">{endText}</div>{/if}
    </div>
  </div>

  {#if !follow}
    <button type="button" class="jump" onclick={jumpToBottom}>
      <Icon icon={ArrowDown} size={14} /> Jump to bottom
    </button>
  {/if}
</div>

<style>
  .log {
    position: relative;
    display: flex;
    flex: 1 1 auto;
    flex-direction: column;
    min-height: 0;
    background: var(--term-bg);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
  }
  .log:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .toolbar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-2);
    padding: var(--sp-2) var(--sp-3);
    border-bottom: 1px solid var(--brand-line);
  }
  .search {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .count {
    font-size: var(--fs-sm);
    color: var(--text-muted);
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }
  .actions {
    display: flex;
    gap: var(--sp-2);
  }
  .viewport {
    flex: 1 1 auto;
    min-height: 0;
    overflow: auto;
    padding: var(--sp-3) var(--sp-4);
  }
  .lines {
    font-family: var(--mono);
    font-size: var(--fs-sm);
    line-height: var(--lh);
    color: var(--term-fg);
  }
  .line {
    white-space: pre;
    min-height: 1lh;
  }
  .lines.wrap .line {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }
  .hit {
    background: var(--brand-wash);
    color: var(--warn);
    border-radius: 2px;
  }
  .bold {
    font-weight: 600;
  }
  .dim {
    opacity: 0.6;
  }
  .italic {
    font-style: italic;
  }
  .underline {
    text-decoration: underline;
  }
  .empty {
    margin: 0;
    font-style: normal;
    color: var(--term-fg);
  }
  .end {
    margin-top: var(--sp-2);
    font-style: normal;
    color: var(--term-fg);
  }
  .end.ok {
    color: var(--ansi-2);
  }
  .end.danger {
    color: var(--ansi-1);
  }
  .end.warn {
    color: var(--ansi-3);
  }
  .end.info {
    color: var(--brand);
  }
  .jump {
    position: absolute;
    right: var(--sp-4);
    bottom: var(--sp-4);
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    padding: 0 var(--sp-3);
    height: 30px;
    border: 1px solid var(--brand-line);
    border-radius: 999px;
    background: var(--brand-wash);
    color: var(--text);
    font-size: var(--fs-sm);
    box-shadow: 0 8px 32px oklch(20% 0.1 265 / 0.12);
  }
  .jump:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
</style>
