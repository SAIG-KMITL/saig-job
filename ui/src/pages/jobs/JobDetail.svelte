<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import { emptyLogText, statusTone } from '$lib/utils/status';
  import { untrack } from 'svelte';
  import Ban from '~icons/material-symbols/block-outline';
  import Copy from '~icons/material-symbols/content-copy-outline';
  import { api, ApiError } from '$lib/api/api';
  import Button from '$lib/components/Button.svelte';
  import CodeEditor from '$lib/components/CodeEditor.svelte';
  import ConfirmDialog from '$lib/components/ConfirmDialog.svelte';
  import CopyButton from '$lib/components/CopyButton.svelte';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import LogView from '$lib/components/LogView.svelte';
  import StatusBadge from '$lib/components/StatusBadge.svelte';
  import Tabs from '$lib/components/Tabs.svelte';
  import { openWs, type WsHandle } from '$lib/api/ws';
  import { navigate } from '$lib/stores/route.svelte';
  import { toast } from '$lib/stores/toasts.svelte';
  import type { PageProps, Tab } from '$lib/api/types';
  import { isActive } from './jobList';
  import { endLine, logFileName, specOf, type JobRow } from './detail';
  import JobDetails from './JobDetails.svelte';
  import { toYaml } from '$lib/utils/yaml';

  // ============================
  // Config
  // ============================

  const POLL_MS = 3000;
  const TABS: Tab[] = [
    { id: 'logs', label: 'Logs' },
    { id: 'details', label: 'Details' },
    { id: 'spec', label: 'Spec' },
  ];
  const DEFAULT_TAB = 'logs';

  // ============================
  // Types
  // ============================

  interface LogChunk {
    type: 'chunk';
    text: string;
    offset: number;
  }

  interface LogEnd {
    type: 'end';
    status: string;
    exit_code: number | null;
  }

  type LogMessage = LogChunk | LogEnd;

  // ============================
  // State
  // ============================

  let { params, query }: PageProps = $props();
  const jobId = $derived(Number(params.id));
  let tab = $state(untrack(() => query.get('tab') ?? DEFAULT_TAB));
  let job = $state<JobRow | null>(null);
  let notFound = $state(false);
  let nowS = $state(Date.now() / 1000);
  let logText = $state('');
  let endText = $state('');
  let logOffset = $state(0);
  let confirmOpen = $state(false);

  // ============================
  // Derived
  // ============================

  const active = $derived(job !== null && isActive(job.status));
  const specText = $derived(job === null ? '' : toYaml(specOf(job)));
  const cliLogs = $derived(`saig-job logs -f ${jobId}`);

  // ============================
  // Helpers
  // ============================

  async function loadJob(): Promise<void> {
    const reply = await api<{ job: JobRow }>('GET', `/jobs/${jobId}`).catch((error: unknown) => {
      notFound = error instanceof ApiError && error.status === 404;
      return null;
    });
    if (!reply) return;
    job = reply.job;
    nowS = Date.now() / 1000;
  }

  function onLogMessage(data: unknown): void {
    const message = data as LogMessage;
    if (message.type === 'chunk') {
      logText += message.text;
      logOffset = message.offset;
    }
    if (message.type === 'end') {
      endText = endLine(message.status, message.exit_code);
      void loadJob();
    }
  }

  async function cancelJob(): Promise<void> {
    await api('POST', `/jobs/${jobId}/cancel`).catch(() => null);
    toast(`Cancel sent for job #${jobId}`, 'info');
    await loadJob();
  }

  function clone(): void {
    navigate(`/submit?clone=${jobId}`);
  }

  // ============================
  // Effects
  // ============================

  $effect(() => {
    void jobId;
    void loadJob();
  });

  $effect(() => {
    if (!active) return;
    const timer = setInterval(loadJob, POLL_MS);
    return () => clearInterval(timer);
  });

  $effect(() => {
    void jobId;
    logText = '';
    endText = '';
    logOffset = 0;
    const socket: WsHandle = untrack(() =>
      openWs(() => `/ws/logs/${jobId}?offset=${logOffset}`, {
        reconnect: true,
        onMessage: (data) => {
          onLogMessage(data);
          if ((data as LogMessage).type === 'end') socket.close();
        },
      }),
    );
    return () => socket.close();
  });
</script>

<div class="page">
  {#if notFound}
    <EmptyState title="Job not found" text="It may have been removed, or it belongs to another user." />
  {:else if job}
    <header class="head">
      <div class="title">
        <h1>Job {job.id}: {job.name}</h1>
        <StatusBadge status={job.status} />
      </div>
      <div class="actions">
        {#if active}
          <Button variant="danger" size="sm" onclick={() => (confirmOpen = true)}>
            <Icon icon={Ban} size={14} /> Cancel
          </Button>
        {/if}
        <Button size="sm" onclick={clone}>
          <Icon icon={Copy} size={14} /> Clone
        </Button>
        <span class="cli"><CopyButton text={cliLogs} label="Copy CLI command" /> <code>{cliLogs}</code></span>
      </div>
    </header>

    <Tabs tabs={TABS} bind:active={tab} underline />

    {#if tab === 'logs'}
      <div class="logs">
        <LogView
          text={logText}
          filename={logFileName(job)}
          {endText}
          endTone={statusTone(job.status)}
          empty={emptyLogText(job.status)}
        />
      </div>
    {:else if tab === 'details'}
      <JobDetails {job} {nowS} />
    {:else}
      <div class="spec">
        <div class="spec-tools"><CopyButton text={specText} label="Copy spec" /></div>
        <CodeEditor value={specText} language="yaml" readonly />
      </div>
    {/if}
  {/if}

  <ConfirmDialog
    bind:open={confirmOpen}
    title="Cancel job #{jobId}?"
    message="The job stops and its GPU memory is freed."
    confirmLabel="Cancel job"
    danger
    onconfirm={cancelJob}
  />
</div>

<style>
  .page {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
  }
  .spec {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
    height: 480px;
  }
  .spec-tools {
    display: flex;
    justify-content: flex-end;
  }
  .head {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
  }
  .title {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    min-width: 0;
  }
  h1 {
    margin: 0;
    font-size: var(--fs-xl);
    overflow-wrap: anywhere;
  }
  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--sp-2);
  }
  .cli {
    display: inline-flex;
    align-items: center;
    gap: var(--sp-2);
    margin-left: var(--sp-2);
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
  .cli code {
    font-family: var(--mono);
  }
  .logs {
    display: flex;
    flex-direction: column;
    min-height: 160px;
    max-height: calc(100vh - 280px);
  }
</style>
