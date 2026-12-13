<script lang="ts">
  import { onMount } from 'svelte';
  import { fade } from 'svelte/transition';
  import { EXIT_MS, tokenMs } from '$lib/components/motion';
  import CommandPalette from '$lib/components/CommandPalette.svelte';
  import Skeleton from '$lib/components/Skeleton.svelte';
  import Toasts from '$lib/components/Toasts.svelte';
  import { loadSession } from '$lib/api/auth';
  import { ROUTES } from './routes';
  import { installShortcuts } from './shortcuts';
  import { watchJobs } from '$lib/stores/notifications.svelte';
  import { route, startRouter } from '$lib/stores/route.svelte';
  import { session } from '$lib/stores/session.svelte';
  import { initSidebar } from '$lib/stores/ui.svelte';
  import AppShell from '$lib/components/shell/AppShell.svelte';
  import ShortcutsModal from '$lib/components/shell/ShortcutsModal.svelte';

  onMount(() => {
    initSidebar();
    const stopShortcuts = installShortcuts();
    let stopRouter = (): void => {};
    void loadSession().then(() => {
      stopRouter = startRouter(ROUTES);
    });
    return () => {
      stopShortcuts();
      stopRouter();
    };
  });

  $effect(() => {
    if (session.me === null) return;
    return watchJobs();
  });
</script>

{#snippet pageBody(current: Extract<NonNullable<typeof route.current>, { kind: 'match' }>)}
  {#if route.component}
    {@const Page = route.component}
    <Page params={current.params} query={current.query} />
  {:else if route.failed}
    <p class="load-error" role="alert">This page failed to load. Reload to try again.</p>
  {:else}
    <div class="page-loading" aria-busy="true" aria-label="Loading page">
      <Skeleton width="40%" height="28px" />
      <Skeleton height="180px" />
    </div>
  {/if}
{/snippet}

{#if route.current?.kind === 'match'}
  {@const current = route.current}
  {#if current.route.meta.shell}
    <AppShell full={current.route.meta.full}>
      {@render pageBody(current)}
    </AppShell>
  {:else}
    {#key current}
      <div
        class="page-fade"
        in:fade={{ duration: tokenMs('--t-med'), delay: EXIT_MS }}
        out:fade={{ duration: EXIT_MS }}
      >
        {@render pageBody(current)}
      </div>
    {/key}
  {/if}
{/if}

<Toasts />
<CommandPalette />
<ShortcutsModal />

<style>
  .page-loading {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
  }
  .load-error {
    color: var(--bad);
    padding: var(--sp-5);
  }
</style>
