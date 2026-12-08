<script lang="ts">
  import { untrack } from 'svelte';
  import type { PageProps } from '$lib/types';
  import Button from '$lib/components/Button.svelte';
  import { toast } from '$lib/stores/toasts.svelte';
  import {
    loadTerminalFont,
    MAX_SESSIONS,
    terminals,
    watchTerminalTheme,
    type SessionStatus,
    type ShellSession,
    type StoreSnapshot,
  } from '$lib/terminals';
  import TabStrip from './terminal/TabStrip.svelte';

  // ============================
  // Config
  // ============================

  const CWD_PARAM = 'cwd';
  const FULL_LIMIT_TEXT = `Up to ${MAX_SESSIONS} shells at once. Close one first.`;
  const FORBIDDEN_TEXT = 'Terminal access is not allowed for this account.';

  let { query }: PageProps = $props();

  // ============================
  // State
  // ============================

  let snap = $state.raw<StoreSnapshot>(terminals.snapshot());
  let body = $state<HTMLElement | undefined>();

  const active = $derived<ShellSession | null>(snap.sessions.find((session) => session.id === snap.activeId) ?? null);

  // ============================
  // Helpers
  // ============================

  function openShell(cwd?: string): void {
    if (terminals.add(cwd) === null) toast(FULL_LIMIT_TEXT, 'warn');
  }

  function bannerText(status: SessionStatus): string {
    if (status.kind === 'ended') return `Session ended (code ${status.code})`;
    return FORBIDDEN_TEXT;
  }

  // ============================
  // Entry point
  // ============================

  $effect(() => {
    snap = terminals.snapshot();
    return terminals.subscribe((next) => (snap = next));
  });

  $effect(() => watchTerminalTheme());

  $effect(() => {
    const cwd = query.get(CWD_PARAM) ?? undefined;
    const hasShells = untrack(() => snap.sessions.length > 0);
    if (cwd !== undefined || !hasShells) void loadTerminalFont().then(() => openShell(cwd));
  });

  $effect(() => {
    const view = active?.view;
    if (!view || !body) return;
    body.replaceChildren(view.host);
    view.fit();
    view.focus();
    const observer = new ResizeObserver(() => view.fit());
    observer.observe(body);
    return () => observer.disconnect();
  });
</script>

<div class="term-page">
  <TabStrip
    sessions={snap.sessions}
    activeId={snap.activeId}
    onselect={(id) => terminals.activate(id)}
    onclose={(id) => terminals.close(id)}
    onrename={(id, title) => terminals.rename(id, title)}
    onadd={() => openShell()}
  />
  {#if active && active.status.kind !== 'live'}
    <div class="banner" role="status">
      <span>{bannerText(active.status)}</span>
      {#if active.status.kind === 'ended'}
        <Button size="sm" variant="primary" onclick={() => terminals.restart(active.id)}>Restart</Button>
      {/if}
    </div>
  {/if}
  <div class="body" bind:this={body}></div>
</div>

<style>
  .term-page {
    display: flex;
    flex: 1;
    flex-direction: column;
    min-height: 0;
    background: var(--term-bg);
    color: var(--term-fg);
  }
  .banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    padding: var(--sp-2) var(--sp-3);
    background: var(--brand-wash);
    color: var(--text);
    font-size: var(--fs-sm);
  }
  .body {
    flex: 1;
    min-height: 0;
    margin-top: var(--sp-3);
    padding: var(--sp-3);
    overflow: hidden;
    background: var(--term-bg);
    border: 1.5px solid var(--term-border);
    border-radius: 12px;
  }
  .body:focus-within {
    box-shadow: inset 0 0 0 2px var(--accent);
  }
  .body :global(.term-host) {
    height: 100%;
  }
  .body :global(.xterm-viewport),
  .body :global(.xterm-scrollable-element) {
    background-color: var(--term-bg) !important;
  }
  .body :global(.xterm-helper-textarea) {
    outline: none;
    border: none;
    background: transparent;
  }
  @font-face {
    font-family: 'Symbols Nerd Font Mono';
    src: url('/fonts/SymbolsNerdFontMono.woff2') format('woff2');
    font-display: block;
  }
</style>
