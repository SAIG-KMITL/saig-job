<script lang="ts">
  import { onMount } from 'svelte';
  import { api } from '$lib/api';
  import Button from '$lib/components/Button.svelte';
  import Card from '$lib/components/Card.svelte';
  import CodeEditor from '$lib/components/CodeEditor.svelte';
  import PathPicker from '$lib/components/PathPicker.svelte';
  import Tabs from '$lib/components/Tabs.svelte';
  import { currentUser } from '$lib/stores/session.svelte';
  import { navigate } from '$lib/stores/route.svelte';
  import { toast } from '$lib/stores/toasts.svelte';
  import type { JobSummary, PageProps, Tab } from '$lib/types';
  import FormPane from './submit/FormPane.svelte';
  import PlanCard, { type PlanStatus } from './submit/PlanCard.svelte';
  import { queuedAhead } from './submit/plan';
  import {
    canonicalYaml,
    emptyForm,
    formToSpec,
    formYaml,
    parseSpecYaml,
    prefillFromQuery,
    specFromJobRow,
    specToForm,
    submitBody,
    type JobRow,
    type JobSpec,
    type SubmitForm,
    type SubmitLimits,
  } from './submit/spec';

  // ============================
  // Config
  // ============================

  const CHECK_DEBOUNCE_MS = 400;
  const YAML_EXT = ['.yaml', '.yml'];
  const TABS: Tab[] = [
    { id: 'form', label: 'Form' },
    { id: 'yaml', label: 'YAML' },
  ];
  const FALLBACK_HOME = '/';

  // ============================
  // Types
  // ============================

  interface CheckReply {
    spec: JobSpec;
  }

  interface SubmitReply {
    job_id: number;
  }

  interface TemplateReply {
    job_yaml: string;
  }

  interface FileText {
    text: string;
  }

  interface JobReply {
    job: JobRow;
  }

  interface QueueReply {
    jobs: JobSummary[];
  }

  // ============================
  // State
  // ============================

  let props: PageProps = $props();

  const home = currentUser()?.home ?? FALLBACK_HOME;

  let form = $state<SubmitForm>(emptyForm(home));
  let yamlText = $state('');
  let yamlError = $state('');
  let activeTab = $state('form');
  let followLogs = $state(true);
  let busy = $state(false);
  let limits = $state<SubmitLimits | null>(null);
  let planStatus = $state<PlanStatus>('idle');
  let planError = $state('');
  let queued = $state<number | null>(null);
  let yamlPickerOpen = $state(false);

  const spec = $derived(formToSpec(form));

  // ============================
  // Helpers
  // ============================

  function errorMessage(caught: unknown): string {
    return caught instanceof Error ? caught.message : 'Something went wrong.';
  }

  function yamlCanonicalOrNull(text: string): string | null {
    try {
      return canonicalYaml(parseSpecYaml(text));
    } catch {
      return null;
    }
  }

  function applyForm(next: SubmitForm): void {
    form = next;
    yamlText = formYaml(next);
    yamlError = '';
  }

  function formFromQuery(query: URLSearchParams): SubmitForm {
    const prefill = prefillFromQuery(query);
    const base = emptyForm(prefill.workdir ?? home);
    if (prefill.notebook !== undefined) return { ...base, kind: 'notebook', notebook: prefill.notebook };
    return { ...base, command: prefill.command ?? '' };
  }

  async function formFromClone(id: string): Promise<SubmitForm> {
    const reply = await api<JobReply>('GET', `/jobs/${encodeURIComponent(id)}`);
    return specToForm(specFromJobRow(reply.job), reply.job.workdir ?? home);
  }

  // ============================
  // Main logic
  // ============================

  async function loadLimits(): Promise<void> {
    try {
      limits = await api<SubmitLimits>('GET', '/limits');
    } catch (caught) {
      toast(errorMessage(caught), 'danger');
    }
  }

  async function prefill(): Promise<void> {
    const cloneId = props.query.get('clone');
    try {
      applyForm(cloneId ? await formFromClone(cloneId) : formFromQuery(props.query));
    } catch (caught) {
      applyForm(emptyForm(home));
      toast(errorMessage(caught), 'danger');
    }
  }

  function onYamlInput(text: string): void {
    yamlText = text;
    try {
      form = specToForm(parseSpecYaml(text), form.workdir);
      yamlError = '';
    } catch (caught) {
      yamlError = errorMessage(caught);
    }
  }

  async function loadTemplate(): Promise<void> {
    try {
      const reply = await api<TemplateReply>('GET', '/templates');
      onYamlInput(reply.job_yaml);
    } catch (caught) {
      toast(errorMessage(caught), 'danger');
    }
  }

  async function onYamlPick(path: string): Promise<void> {
    try {
      const reply = await api<FileText>('GET', `/files/read?path=${encodeURIComponent(path)}`);
      onYamlInput(reply.text);
    } catch (caught) {
      toast(errorMessage(caught), 'danger');
    }
  }

  async function runCheck(body: ReturnType<typeof submitBody>): Promise<void> {
    planStatus = 'checking';
    try {
      const [, queue] = await Promise.all([
        api<CheckReply>('POST', '/jobs/check', body),
        api<QueueReply>('GET', '/queue'),
      ]);
      planStatus = 'ok';
      planError = '';
      queued = queuedAhead(queue.jobs);
    } catch (caught) {
      planStatus = 'error';
      planError = errorMessage(caught);
      queued = null;
    }
  }

  async function submit(): Promise<void> {
    if (busy) return;
    busy = true;
    try {
      const reply = await api<SubmitReply>('POST', '/jobs', submitBody(form));
      toast(`Job #${reply.job_id} submitted`, 'ok');
      if (followLogs) navigate(`/jobs/${reply.job_id}`);
    } catch (caught) {
      toast(errorMessage(caught), 'danger');
    } finally {
      busy = false;
    }
  }

  function onKey(event: KeyboardEvent): void {
    if (!(event.ctrlKey || event.metaKey) || event.key !== 'Enter') return;
    event.preventDefault();
    void submit();
  }

  // Form edits rewrite the YAML, unless the YAML is mid-edit and invalid.
  $effect(() => {
    const next = formYaml(form);
    const current = yamlCanonicalOrNull(yamlText);
    if (current === null || current === next) return;
    yamlText = next;
    yamlError = '';
  });

  // Checks are debounced; each new form value restarts the timer.
  $effect(() => {
    const body = submitBody(form);
    const timer = setTimeout(() => void runCheck(body), CHECK_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  });

  onMount(() => {
    void loadLimits();
    void prefill();
  });
</script>

<svelte:window onkeydown={onKey} />

<h1 class="title">New job</h1>

<div class="layout">
  <section class="left">
    <Tabs tabs={TABS} bind:active={activeTab} />

    {#if activeTab === 'form'}
      <Card>
        <FormPane bind:form {limits} {home} />
      </Card>
    {:else}
      <div class="toolbar">
        <Button size="sm" onclick={loadTemplate}>Load template</Button>
        <Button size="sm" onclick={() => (yamlPickerOpen = true)}>Open from file</Button>
      </div>
      <div class="editor">
        <CodeEditor value={yamlText} language="yaml" onchange={onYamlInput} />
      </div>
      {#if yamlError}
        <p class="error" role="alert">{yamlError}</p>
      {/if}
    {/if}

    <PathPicker
      bind:open={yamlPickerOpen}
      mode="file"
      ext={YAML_EXT}
      start={form.workdir || home}
      title="Open job.yaml"
      onpick={onYamlPick}
    />
  </section>

  <aside class="right">
    <PlanCard
      spec={spec}
      status={planStatus}
      error={planError}
      queued={queued}
      bind:followLogs
      busy={busy}
      onsubmit={submit}
    />
  </aside>
</div>

<style>
  .title {
    font-size: var(--fs-2xl);
    margin-bottom: var(--sp-4);
  }

  .layout {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--sp-5);
    align-items: start;
  }

  .left {
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    min-width: 0;
  }

  .toolbar {
    display: flex;
    gap: var(--sp-2);
  }

  .editor {
    height: 520px;
  }

  .error {
    color: var(--danger);
    margin: 0;
    overflow-wrap: anywhere;
  }

  @media (max-width: 1100px) {
    .layout {
      grid-template-columns: 1fr;
    }
  }
</style>
