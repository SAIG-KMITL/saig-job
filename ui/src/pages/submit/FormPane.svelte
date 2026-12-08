<script lang="ts">
  import Icon from '$lib/components/Icon.svelte';
  import Plus from '~icons/material-symbols/add';
  import X from '~icons/material-symbols/close';
  import Button from '$lib/components/Button.svelte';
  import Field from '$lib/components/Field.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import Input from '$lib/components/Input.svelte';
  import PathPicker from '$lib/components/PathPicker.svelte';
  import Select from '$lib/components/Select.svelte';
  import Textarea from '$lib/components/Textarea.svelte';
  import { relativePath } from '$lib/paths';
  import type { SelectOption } from '$lib/types';
  import { formatTimeout, type EnvRow, type MountRow, type RunKind, type SubmitForm, type SubmitLimits } from './spec';

  // ============================
  // Config
  // ============================

  const MOUNT_MODE_OPTIONS: SelectOption[] = [
    { value: 'ro', label: 'read only' },
    { value: 'rw', label: 'read & write' },
  ];
  const VRAM_STEP_GB = '0.5';
  const NOTEBOOK_EXT = ['.ipynb'];
  const KIND_OPTIONS: { value: RunKind; label: string }[] = [
    { value: 'command', label: 'Command' },
    { value: 'notebook', label: 'Notebook' },
  ];

  interface Props {
    form: SubmitForm;
    limits: SubmitLimits | null;
    home: string;
  }

  let { form = $bindable(), limits, home }: Props = $props();

  // ============================
  // State
  // ============================

  let notebookPickerOpen = $state(false);
  let folderPickerOpen = $state(false);

  // ============================
  // Helpers
  // ============================

  function vramHint(): string {
    return limits ? `Your limit: ${limits.limits.max_vram_gb} GB` : '';
  }

  function timeoutHint(): string {
    return limits ? `Your limit: ${formatTimeout(limits.limits.max_timeout_s)}` : '';
  }

  function emptyEnv(): EnvRow {
    return { key: '', value: '' };
  }

  function emptyMount(): MountRow {
    return { source: '', target: '', mode: 'rw' };
  }

  function removeAt<T>(rows: T[], index: number): T[] {
    return rows.filter((_, position) => position !== index);
  }

  // ============================
  // Main logic
  // ============================

  function addEnv(): void {
    form.env = [...form.env, emptyEnv()];
  }

  function removeEnv(index: number): void {
    form.env = removeAt(form.env, index);
  }

  function addMount(): void {
    form.mounts = [...form.mounts, emptyMount()];
  }

  function removeMount(index: number): void {
    form.mounts = removeAt(form.mounts, index);
  }

  function setKind(kind: RunKind): void {
    form.kind = kind;
  }

  function onNotebookPick(path: string): void {
    form.notebook = relativePath(form.workdir, path);
  }

  function onFolderPick(path: string): void {
    form.workdir = path;
  }

  function onVramSlider(event: Event): void {
    form.vram = (event.currentTarget as HTMLInputElement).value;
  }
</script>

<div class="form">
  <Field label="Type">
    <div class="segmented" role="group" aria-label="Type">
      {#each KIND_OPTIONS as option (option.value)}
        <Button
          variant={form.kind === option.value ? 'primary' : 'secondary'}
          size="sm"
          onclick={() => setKind(option.value)}
        >
          {option.label}
        </Button>
      {/each}
    </div>
  </Field>

  {#if form.kind === 'command'}
    <Field label="Command" id="submit-command" hint="Runs in the working folder. Example: python train.py">
      <Textarea id="submit-command" bind:value={form.command} rows={3} placeholder="python train.py" />
    </Field>
  {:else}
    <Field label="Notebook" id="submit-notebook" hint="Path inside the working folder, like train.ipynb">
      <div class="row">
        <Input id="submit-notebook" bind:value={form.notebook} mono placeholder="train.ipynb" />
        <Button onclick={() => (notebookPickerOpen = true)}>Choose</Button>
      </div>
    </Field>
  {/if}

  <Field label="Name" id="submit-name" hint="Letters, digits, . _ -. Default is the folder name.">
    <Input id="submit-name" bind:value={form.name} placeholder="train" />
  </Field>

  <Field label="Working folder" id="submit-workdir">
    <div class="row">
      <Input id="submit-workdir" bind:value={form.workdir} mono placeholder={home} />
      <Button onclick={() => (folderPickerOpen = true)}>Browse</Button>
    </div>
  </Field>

  <Field label="VRAM GB" id="submit-vram" hint={vramHint()}>
    <div class="row">
      <Input id="submit-vram" type="number" bind:value={form.vram} width="120px" />
      {#if limits}
        <input
          class="slider"
          type="range"
          min={VRAM_STEP_GB}
          max={limits.limits.max_vram_gb}
          step={VRAM_STEP_GB}
          value={form.vram || VRAM_STEP_GB}
          aria-label="VRAM GB slider"
          oninput={onVramSlider}
        />
      {/if}
    </div>
  </Field>

  <div class="pair">
    <Field label="CPUs" id="submit-cpus" hint="Empty = server default">
      <Input id="submit-cpus" type="number" bind:value={form.cpus} />
    </Field>
    <Field label="Memory GB" id="submit-mem" hint="Empty = server default">
      <Input id="submit-mem" type="number" bind:value={form.mem} />
    </Field>
  </div>

  <Field label="Timeout" hint={timeoutHint()}>
    <div class="row">
      <Input type="number" bind:value={form.timeoutHours} width="96px" placeholder="0" />
      <span class="unit">h</span>
      <Input type="number" bind:value={form.timeoutMinutes} width="96px" placeholder="0" />
      <span class="unit">m</span>
    </div>
  </Field>

  <Field label="Environment">
    <div class="stack">
      {#each form.env as item, index (index)}
        <div class="row">
          <Input bind:value={item.key} mono placeholder="KEY" />
          <Input bind:value={item.value} mono placeholder="value" />
          <IconButton label="Remove variable" icon={X} onclick={() => removeEnv(index)} />
        </div>
      {/each}
      <div>
        <Button size="sm" onclick={addEnv}><Icon icon={Plus} size={16} /> Add variable</Button>
      </div>
    </div>
  </Field>

  <Field label="Mounts" hint="Name from your Files, then the path inside the job">
    <div class="stack">
      {#each form.mounts as item, index (index)}
        <div class="row">
          <Input bind:value={item.source} mono placeholder="datasets" />
          <Input bind:value={item.target} mono placeholder="/data" />
          <Select bind:value={item.mode} options={MOUNT_MODE_OPTIONS} />
          <IconButton label="Remove mount" icon={X} onclick={() => removeMount(index)} />
        </div>
      {/each}
      <div>
        <Button size="sm" onclick={addMount}><Icon icon={Plus} size={16} /> Add mount</Button>
      </div>
    </div>
  </Field>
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
    gap: var(--sp-4);
  }

  .row {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    flex-wrap: wrap;
  }

  .stack {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }

  .pair {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: var(--sp-4);
  }

  .segmented {
    display: inline-flex;
    gap: var(--sp-2);
  }

  .unit {
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }

  .slider {
    flex: 1;
    min-width: 160px;
    accent-color: var(--accent);
  }
</style>
