<script lang="ts">
  import { onMount } from 'svelte';
  import CommandPalette from '$lib/components/CommandPalette.svelte';
  import Toasts from '$lib/components/Toasts.svelte';
  import { loadSession } from '$lib/auth';
  import { ROUTES } from '$lib/routes';
  import { installShortcuts } from '$lib/shortcuts';
  import { watchJobs } from '$lib/stores/notifications.svelte';
  import { route, startRouter } from '$lib/stores/route.svelte';
  import { session } from '$lib/stores/session.svelte';
  import { initSidebar } from '$lib/stores/ui.svelte';
  import AppShell from '$lib/shell/AppShell.svelte';
  import ShortcutsModal from '$lib/shell/ShortcutsModal.svelte';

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

{#if route.current?.kind === 'match'}
  {@const current = route.current}
  {@const Page = current.route.component}
  {#if current.route.meta.shell}
    <AppShell full={current.route.meta.full}>
      <Page params={current.params} query={current.query} />
    </AppShell>
  {:else}
    <Page params={current.params} query={current.query} />
  {/if}
{/if}

<Toasts />
<CommandPalette />
<ShortcutsModal />
