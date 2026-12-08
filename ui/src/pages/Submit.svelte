<script lang="ts">
  import { onMount, tick } from 'svelte';
  import { api } from '$lib/api';
  import Button from '$lib/components/Button.svelte';
  import Checkbox from '$lib/components/Checkbox.svelte';
  import CodeEditor from '$lib/components/CodeEditor.svelte';
  import CopyButton from '$lib/components/CopyButton.svelte';
  import PathPicker from '$lib/components/PathPicker.svelte';
  import { currentUser } from '$lib/stores/session.svelte';
  import { navigate } from '$lib/stores/route.svelte';
  import { toast } from '$lib/stores/toasts.svelte';
  import type { JobSummary, PageProps } from '$lib/types';
  import FormPane from './submit/FormPane.svelte';
  import { planSummary, queuedAhead, type PlanStatus } from './submit/plan';
  import {
    canonicalYaml,
    emptyForm,
    formToSpec,
    formYaml,
    parseSpecYaml,
    prefillFromQuery,
    specFromJobRow,
    specToCommand,
    specToForm,
    submitBody,
    type JobRow,
    type JobSpec,
    type SubmitForm,
    type SubmitLimits,
  } from './submit/spec';
  import {
    fieldMessages,
    FIELD_IDS,
    firstErrorKey,
    formErrors,
    hasErrors,
    serverErrorField,
    visibleErrors,
    type FieldKey,
    type Touched,
  } from './submit/validate';

  // ============================
  // Config
  // ============================

  const CHECK_DEBOUNCE_MS = 400;
  const YAML_EXT = ['.yaml', '.yml'];
  const FALLBACK_HOME = '/';
  const MORE_OPTIONS_KEY = 'saig.submit.moreOptions';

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
  let yamlMode = $state(false);
  let followLogs = $state(true);
  let busy = $state(false);
  let limits = $state<SubmitLimits | null>(null);
  let planStatus = $state<PlanStatus>('idle');
  let planError = $state('');
  let queued = $state<number | null>(null);
  let yamlPickerOpen = $state(false);
  let moreOpen = $state(readMoreOptions());
  let touched = $state<Touched>({});
  let attempted = $state(false);

  const spec = $derived(formToSpec(form));
  const cli = $derived(specToCommand(spec));
  const maxVram = $derived(limits ? limits.limits.max_vram_gb : null);
  const clientErrors = $derived(formErrors(form, maxVram));
  const shownErrors = $derived(visibleErrors(clientErrors, touched, attempted));
  const serverKey = $derived(planStatus === 'error' ? serverErrorField(planError) : null);
  const messages = $derived(fieldMessages(shownErrors, planStatus === 'error' ? planError : '', serverKey));
  const generalError = $derived(planStatus === 'error' && serverKey === null ? planError : '');
  const summary = $derived(planSummary(planStatus, queued));

  // ============================
  // Helpers
  // ============================

  function errorMessage(caught: unknown): string {
    return caught instanceof Error ? caught.message : 'Something went wrong.';
  }

  function readMoreOptions(): boolean {
    return localStorage.getItem(MORE_OPTIONS_KEY) === 'true';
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

  function touch(key: FieldKey): void {
    touched = { ...touched, [key]: true };
  }

  function focusField(key: FieldKey): void {
    const element = document.getElementById(FIELD_IDS[key]);
    const target = element?.querySelector<HTMLElement>('[contenteditable="true"]') ?? element;
    target?.focus();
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

  function toggleYaml(): void {
    yamlMode = !yamlMode;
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

  async function revealError(key: FieldKey): Promise<void> {
    yamlMode = false;
    if (key === 'env' || key === 'mounts') moreOpen = true;
    await tick();
    focusField(key);
  }

  async function submit(): Promise<void> {
    if (busy) return;
    attempted = true;
    const badKey = firstErrorKey(clientErrors);
    if (badKey !== null) {
      await revealError(badKey);
      return;
    }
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

  // Checks run only when the form is complete, so the first load shows no red text.
  $effect(() => {
    if (hasErrors(clientErrors)) {
      planStatus = 'idle';
      planError = '';
      queued = null;
      return;
    }
    const body = submitBody(form);
    const timer = setTimeout(() => void runCheck(body), CHECK_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  });

  $effect(() => {
    localStorage.setItem(MORE_OPTIONS_KEY, String(moreOpen));
  });

  onMount(() => {
    void loadLimits();
    void prefill();
  });
</script>

<svelte:window onkeydown={onKey} />

<div class="page">
  <header class="head">
    <h1 class="title">New job</h1>
    <Button variant="ghost" size="sm" onclick={toggleYaml}>{yamlMode ? 'Back to form' : 'Edit as YAML'}</Button>
  </header>

  <div class="body">
    {#if yamlMode}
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
    {:else}
      <FormPane bind:form {limits} {home} {messages} bind:moreOpen ontouch={touch} />
    {/if}
  </div>

  <footer class="bar">
    {#if generalError}
      <p class="general" role="alert">{generalError}</p>
    {/if}
    <div class="bar-row">
      <div class="cli">
        <code>{cli}</code>
        <CopyButton text={cli} label="Copy command" />
      </div>
      <div class="actions">
        <span class="summary">{summary}</span>
        <Checkbox bind:checked={followLogs}>Open logs after</Checkbox>
        <Button variant="primary" loading={busy} disabled={busy} onclick={submit}>Submit job</Button>
      </div>
    </div>
  </footer>

  <PathPicker
    bind:open={yamlPickerOpen}
    mode="file"
    ext={YAML_EXT}
    start={form.workdir || home}
    title="Open job.yaml"
    onpick={onYamlPick}
  />
</div>

<style>
  .page {
    display: flex;
    flex-direction: column;
    min-height: 100%;
  }

  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    max-width: 760px;
    margin-bottom: var(--sp-5);
  }

  .title {
    font-size: var(--fs-2xl);
    margin: 0;
  }

  .body {
    max-width: 760px;
    display: flex;
    flex-direction: column;
    gap: var(--sp-3);
    flex: 1;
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

  .bar {
    position: sticky;
    bottom: 0;
    margin-top: var(--sp-6);
    padding: var(--sp-3) 0;
    background: var(--surface);
    border-top: 1.5px solid var(--brand-line, var(--border));
  }

  .general {
    max-width: 760px;
    margin: 0 0 var(--sp-2);
    color: var(--danger);
    overflow-wrap: anywhere;
  }

  .bar-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-4);
    max-width: 760px;
  }

  .cli {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    min-width: 0;
  }

  .cli code {
    min-width: 0;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .actions {
    display: flex;
    align-items: center;
    gap: var(--sp-3);
    flex-shrink: 0;
  }

  .summary {
    font-size: var(--fs-sm);
    color: var(--text-muted);
    white-space: nowrap;
  }

  @media (max-width: 600px) {
    .cli {
      display: none;
    }

    .bar-row {
      justify-content: flex-end;
    }
  }
</style>
