<script lang="ts">
  import type { Snippet } from 'svelte';
  import Icon from '$lib/components/Icon.svelte';
  import Folder from '~icons/material-symbols/folder-outline';
  import Button from '$lib/components/Button.svelte';
  import CodeEditor from '$lib/components/CodeEditor.svelte';
  import Field from '$lib/components/Field.svelte';
  import Input from '$lib/components/Input.svelte';
  import OptionalRange from '$lib/components/OptionalRange.svelte';
  import PathPicker from '$lib/components/PathPicker.svelte';
  import { relativePath } from '$lib/utils/paths';
  import ChipGroup, { type ChipOption } from './ChipGroup.svelte';
  import { FIELD_IDS, type FieldKey, type FieldMessages } from './validate';
  import {
    folderName,
    formatLongDuration,
    isNotebookPath,
    serverDefaultHints,
    sliderMax,
    type RunKind,
    type SubmitForm,
    type SubmitLimits,
  } from './spec';

  // ============================
  // Config
  // ============================

  const RUN_KIND_OPTIONS: ChipOption[] = [
    { value: 'command', label: 'Run a command' },
    { value: 'notebook', label: 'Run a notebook' },
  ];
  const VRAM_PRESETS_GB = [2, 4, 8, 16, 24];
  const OTHER_VRAM = 'other';
  const OTHER_LABEL = 'Other…';
  const NOTEBOOK_EXT = ['.ipynb'];
  const UNIT_STEP = 1;
  const CPU_MIN = 1;
  const MEM_MIN_GB = 1;
  const TIME_MIN_S = 900;
  const TIME_STEP_S = 900;
  const ENV_HINT = 'One KEY=value per line, like WANDB_MODE=offline. Lines starting with # are ignored.';
  const MOUNT_HINT =
    'One per line, like datasets:/data:ro. Name from your Files, then the path inside the job. Default is read & write.';

  interface Props {
    form: SubmitForm;
    trailing: Snippet;
    limits: SubmitLimits | null;
    home: string;
    messages: FieldMessages;
    ontouch: (key: FieldKey) => void;
  }

  // ============================
  // State
  // ============================

  let { form = $bindable(), trailing, limits, home, messages, ontouch }: Props = $props();

  let notebookPickerOpen = $state(false);
  let folderPickerOpen = $state(false);
  let vramOther = $state(false);

  const maxVram = $derived(limits ? limits.limits.max_vram_gb : null);
  const timeMax = $derived(limits ? limits.limits.max_timeout_s : TIME_MIN_S);
  const maxes = $derived(sliderMax(limits));
  const hints = $derived(limits ? serverDefaultHints(limits) : null);
  const showOtherVram = $derived(vramOther || !isPreset(form.vram));
  const vramSelection = $derived(showOtherVram ? OTHER_VRAM : form.vram);
  const vramOptions = $derived(buildVramOptions(maxVram));
  const vramHint = $derived(limits ? `Your limit: ${limits.limits.max_vram_gb} GB` : '');

  // ============================
  // Helpers
  // ============================

  function isPreset(vram: string): boolean {
    return VRAM_PRESETS_GB.includes(Number(vram));
  }

  function buildVramOptions(maxGb: number | null): ChipOption[] {
    const presets = VRAM_PRESETS_GB.map((gb) => ({
      value: String(gb),
      label: `${gb} GB`,
      disabled: maxGb !== null && gb > maxGb,
    }));
    return [...presets, { value: OTHER_VRAM, label: OTHER_LABEL }];
  }

  function memoryText(gb: number): string {
    return `${gb} GB`;
  }

  // ============================
  // Main logic
  // ============================

  function chooseKind(kind: string): void {
    form.kind = kind as RunKind;
  }

  function chooseVram(value: string): void {
    vramOther = value === OTHER_VRAM;
    if (!vramOther) form.vram = value;
  }

  function onNotebookPick(path: string): void {
    form.notebook = relativePath(form.workdir, path);
  }

  function onFolderPick(path: string): void {
    form.workdir = path;
  }

  $effect(() => {
    if (form.kind !== 'command' || !isNotebookPath(form.command)) return;
    form.notebook = form.command.trim();
    form.command = '';
    form.kind = 'notebook';
  });
</script>

<div class="form">
  <section class="group" aria-labelledby="run-heading">
    <h2 id="run-heading">What to run</h2>
    <div class="fields">
      <div class="kind-row">
        <ChipGroup label="Run type" options={RUN_KIND_OPTIONS} selected={form.kind} onselect={chooseKind} />
        {@render trailing()}
      </div>

      {#if form.kind === 'command'}
        <div oninput={() => ontouch('command')}>
          <Field label="Command" id={FIELD_IDS.command} hint="Runs in the working folder." error={messages.command}>
            <div class="tall">
              <Input
                id={FIELD_IDS.command}
                mono
                autofocus
                bind:value={form.command}
                placeholder="python train.py"
                invalid={messages.command !== undefined}
              />
            </div>
          </Field>
        </div>
      {:else}
        <div oninput={() => ontouch('notebook')}>
          <Field
            label="Notebook"
            id={FIELD_IDS.notebook}
            hint="Path inside the working folder, like train.ipynb"
            error={messages.notebook}
          >
            <div class="row">
              <div class="grow tall">
                <Input
                  id={FIELD_IDS.notebook}
                  mono
                  bind:value={form.notebook}
                  placeholder="train.ipynb"
                  invalid={messages.notebook !== undefined}
                />
              </div>
              <Button onclick={() => (notebookPickerOpen = true)}>
                <Icon icon={Folder} size={16} /> Browse
              </Button>
            </div>
          </Field>
        </div>
      {/if}

      <div oninput={() => ontouch('workdir')}>
        <Field label="Working folder" id={FIELD_IDS.workdir} error={messages.workdir}>
          <div class="row">
            <div class="grow">
              <Input
                id={FIELD_IDS.workdir}
                mono
                bind:value={form.workdir}
                placeholder={home}
                invalid={messages.workdir !== undefined}
              />
            </div>
            <Button onclick={() => (folderPickerOpen = true)}>
              <Icon icon={Folder} size={16} /> Browse
            </Button>
          </div>
        </Field>
      </div>

      <Field label="Name" id="submit-name" hint="Default is the folder name">
        <Input id="submit-name" bind:value={form.name} placeholder={folderName(form.workdir) || 'folder name'} />
      </Field>
    </div>
  </section>

  <section class="group" aria-labelledby="resources-heading">
    <h2 id="resources-heading">Resources</h2>
    <div class="fields">
      <div oninput={() => ontouch('vram')}>
        <Field label="GPU memory" hint={vramHint} error={messages.vram}>
          <ChipGroup label="GPU memory" options={vramOptions} selected={vramSelection} onselect={chooseVram} />
          {#if showOtherVram}
            <div class="other no-spin">
              <Input
                id={FIELD_IDS.vram}
                type="number"
                width="120px"
                bind:value={form.vram}
                placeholder="GB"
                invalid={messages.vram !== undefined}
              />
              <span class="unit">GB</span>
            </div>
          {/if}
        </Field>
      </div>

      <div class="resource-grid">
        <OptionalRange
          id="submit-cpus"
          label="Custom CPUs"
          bind:value={form.cpus}
          min={CPU_MIN}
          max={maxes.cpus}
          step={UNIT_STEP}
          serverDefault={hints?.cpus}
          startValue={limits?.defaults.cpus}
        />
        <OptionalRange
          id="submit-mem"
          label="Custom memory"
          bind:value={form.mem}
          min={MEM_MIN_GB}
          max={maxes.memGb}
          step={UNIT_STEP}
          format={memoryText}
          serverDefault={hints?.mem}
          startValue={limits?.defaults.mem_gb}
        />
        <OptionalRange
          id="submit-time"
          label="Custom time limit"
          bind:value={form.timeoutS}
          min={TIME_MIN_S}
          max={timeMax}
          step={TIME_STEP_S}
          format={formatLongDuration}
          serverDefault={hints?.time}
          startValue={limits?.defaults.timeout_s}
        />
      </div>
    </div>
  </section>

  <section class="group" aria-labelledby="environment-heading">
    <h2 id="environment-heading">Environment</h2>
    <div class="pair-grid">
      <div id={FIELD_IDS.env} oninput={() => ontouch('env')}>
        <Field label="Environment" hint={ENV_HINT} error={messages.env}>
          <div class="editor">
            <CodeEditor bind:value={form.env} language="text" />
          </div>
        </Field>
      </div>

      <div id={FIELD_IDS.mounts} oninput={() => ontouch('mounts')}>
        <Field label="Mounts" hint={MOUNT_HINT} error={messages.mounts}>
          <div class="editor">
            <CodeEditor bind:value={form.mounts} language="text" />
          </div>
        </Field>
      </div>
    </div>
  </section>
</div>

<PathPicker
  bind:open={notebookPickerOpen}
  mode="file"
  ext={NOTEBOOK_EXT}
  start={form.workdir || home}
  title="Choose a notebook"
  onpick={onNotebookPick}
/>

<PathPicker
  bind:open={folderPickerOpen}
  mode="dir"
  start={form.workdir || home}
  title="Choose a working folder"
  onpick={onFolderPick}
/>

<style>
  .form {
    display: flex;
    flex-direction: column;
    gap: var(--sp-5);
  }

  .group + .group {
    border-top: 1px solid var(--line-grey);
    padding-top: var(--sp-5);
  }

  .group h2 {
    margin: 0 0 var(--sp-4);
    font-size: 16px;
    font-weight: 600;
    color: var(--brand-title);
  }

  .fields {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
  }

  .resource-grid,
  .pair-grid {
    display: grid;
    gap: var(--sp-4);
  }

  .resource-grid {
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  }

  .pair-grid {
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  }

  .kind-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-3);
    flex-wrap: wrap;
  }

  .tall :global(.input) {
    height: 44px;
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }

  .grow {
    flex: 1;
    min-width: 0;
  }

  .other {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin-top: var(--sp-2);
  }

  .no-spin :global(input[type='number']) {
    appearance: textfield;
    -moz-appearance: textfield;
  }

  .no-spin :global(input[type='number']::-webkit-inner-spin-button),
  .no-spin :global(input[type='number']::-webkit-outer-spin-button) {
    -webkit-appearance: none;
    margin: 0;
  }

  .unit {
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }

  .editor {
    height: 120px;
  }
</style>
