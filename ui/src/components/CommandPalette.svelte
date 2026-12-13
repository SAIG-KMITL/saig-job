<script lang="ts">
  import { api } from '$lib/api/api';
  import { buildItems, type PaletteItem } from '$lib/styles/palette';
  import { EXIT_MS, glide } from './motion';
  import { fade } from 'svelte/transition';
  import { fuzzyFilter } from '$lib/utils/fuzzy';
  import { logout } from '$lib/api/auth';
  import { currentUser } from '$lib/stores/session.svelte';
  import { navigate } from '$lib/stores/route.svelte';
  import { toggleTheme } from '$lib/stores/theme.svelte';
  import { ui } from '$lib/stores/ui.svelte';
  import type { JobSummary } from '$lib/api/types';

  let query = $state('');
  let selected = $state(0);
  let jobs = $state<JobSummary[]>([]);
  let input = $state<HTMLInputElement | undefined>();

  const items = $derived(buildItems(jobs, currentUser()?.is_admin ?? false, { toggleTheme, logout: logoutAndLeave }));
  const matches = $derived(fuzzyFilter(query, items, (item) => item.label));

  async function loadJobs(): Promise<void> {
    const reply = await api<{ jobs: JobSummary[] }>('GET', '/jobs?all=1').catch(() => ({ jobs: [] }));
    jobs = reply.jobs;
  }

  async function logoutAndLeave(): Promise<void> {
    await logout();
    navigate('/login', true);
  }

  function close(): void {
    ui.paletteOpen = false;
  }

  function run(item: PaletteItem): void {
    close();
    if (item.path) navigate(item.path);
    void item.run?.();
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Escape') close();
    else if (event.key === 'ArrowDown') selected = Math.min(selected + 1, matches.length - 1);
    else if (event.key === 'ArrowUp') selected = Math.max(selected - 1, 0);
    else if (event.key === 'Enter' && matches[selected]) run(matches[selected]);
  }

  $effect(() => {
    if (!ui.paletteOpen) return;
    query = '';
    selected = 0;
    void loadJobs();
    input?.focus();
  });
</script>

{#if ui.paletteOpen}
  <div class="backdrop" transition:fade={{ duration: EXIT_MS }}>
    <button type="button" class="scrim" tabindex="-1" aria-label="Close search" onclick={close}></button>
    <div
      class="palette"
      role="dialog"
      tabindex="-1"
      aria-modal="true"
      aria-label="Search or run"
      in:glide={{ token: '--t-med', y: -8, scale: 0.97 }}
      out:glide={{ duration: EXIT_MS, scale: 0.97 }}
    >
      <input
        bind:this={input}
        class="search"
        type="text"
        placeholder="Search pages, jobs, actions"
        aria-label="Search pages, jobs, actions"
        bind:value={query}
        oninput={() => (selected = 0)}
        onkeydown={onKeydown}
      />
      <ul class="list" role="listbox">
        {#each matches as item, i (item.id)}
          <li role="option" aria-selected={i === selected}>
            <button
              type="button"
              class="row"
              class:selected={i === selected}
              onmouseenter={() => (selected = i)}
              onclick={() => run(item)}
            >
              <span class="group">{item.group}</span>
              <span class="label">{item.label}</span>
              {#if item.hint}<span class="hint">{item.hint}</span>{/if}
            </button>
          </li>
        {:else}
          <li class="none">No match</li>
        {/each}
      </ul>
    </div>
  </div>
{/if}

<style>
  .backdrop {
    position: fixed;
    inset: 0;
    z-index: 100;
    display: flex;
    justify-content: center;
    align-items: flex-start;
    padding-top: 12vh;
  }
  .scrim {
    position: absolute;
    inset: 0;
    border: 0;
    background: color-mix(in srgb, var(--text) 45%, transparent);
  }
  .palette {
    position: relative;
    width: min(560px, calc(100vw - 32px));
    background: var(--panel);
    border: 1px solid var(--line-grey);
    border-radius: var(--r-input);
    box-shadow: 0 8px 32px oklch(20% 0.1 265 / 0.12);
    overflow: hidden;
  }
  .search {
    width: 100%;
    height: 48px;
    padding: 0 var(--sp-4);
    border: 0;
    border-bottom: 1px solid var(--brand-line);
    background: transparent;
    font-size: var(--fs-lg);
  }
  .search:focus-visible {
    border-radius: 0;
    box-shadow: inset 0 -2px 0 var(--brand);
  }
  .list {
    list-style: none;
    margin: 0;
    padding: var(--sp-1);
    max-height: 60vh;
    overflow: auto;
  }
  .row {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    width: 100%;
    height: 36px;
    padding: 0 var(--sp-3);
    border: 0;
    border-radius: var(--r-item);
    background: none;
    text-align: left;
  }
  .row.selected {
    background: var(--brand-wash);
  }
  .group {
    width: 64px;
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .label {
    flex: 1;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .hint {
    font-size: var(--fs-sm);
    color: var(--text-muted);
  }
  .none {
    padding: var(--sp-3);
    color: var(--text-muted);
    text-align: center;
  }
</style>
