<script lang="ts">
  import { middleClick } from '$lib/utils/middleClick';
  import Download from '~icons/material-symbols/download';
  import X from '~icons/material-symbols/close';
  import Button from '$lib/components/Button.svelte';
  import IconButton from '$lib/components/IconButton.svelte';
  import { languageFor } from './languages';
  import { extName } from './paths';
  import { isDirty, type FilesModel } from './model.svelte';
  import Preview from './Preview.svelte';
  import CodeEditor from '$lib/components/CodeEditor.svelte';
  import { toCodeLanguage } from '$lib/utils/codeLanguages';
  import { triggerDownload } from './download';

  // ============================
  // Types
  // ============================
  interface Props {
    model: FilesModel;
  }

  // ============================
  // State
  // ============================
  let { model }: Props = $props();
  const tab = $derived(model.activeEditor);

  // ============================
  // Helpers
  // ============================
  function isEditable(kind: string, mode: string): boolean {
    return kind === 'text' || (kind === 'markdown' && mode === 'edit');
  }
</script>

<section class="pane" aria-label="Editor">
  <div class="tabs" role="tablist">
    {#each model.tabs as item (item.path)}
      <div class="tab" class:active={item.path === model.activeTab} {...middleClick(() => model.closeTab(item.path))}>
        <button
          type="button"
          class="tab-name"
          role="tab"
          aria-selected={item.path === model.activeTab}
          onclick={() => (model.activeTab = item.path)}
        >
          <span class="label">{item.name}</span>
          {#if isDirty(item)}<span class="dirty" aria-label="Unsaved changes"></span>{/if}
        </button>
        <IconButton label="Close {item.name}" icon={X} size={14} onclick={() => model.closeTab(item.path)} />
      </div>
    {/each}
  </div>

  {#if tab}
    <div class="bar">
      <span class="path" title={tab.path}>{tab.path}</span>
      <div class="actions">
        {#if tab.kind === 'markdown'}
          <Button
            size="sm"
            variant="ghost"
            onclick={() => model.setTabMode(tab.path, tab.mode === 'edit' ? 'preview' : 'edit')}
          >
            {tab.mode === 'edit' ? 'Preview' : 'Edit'}
          </Button>
        {/if}
        <IconButton
          label="Download {tab.name}"
          icon={Download}
          size={16}
          onclick={() => triggerDownload(tab.path, tab.name)}
        />
        {#if isEditable(tab.kind, tab.mode)}
          <Button size="sm" variant="primary" disabled={!isDirty(tab)} onclick={() => model.saveTab(tab.path)}>
            Save
          </Button>
        {/if}
      </div>
    </div>
    <div class="body">
      {#if isEditable(tab.kind, tab.mode)}
        {#if tab.loading}
          <p class="status">Loading…</p>
        {:else if tab.error}
          <p class="status error">{tab.error}</p>
        {:else}
          <CodeEditor
            bind:value={() => tab.text, (text) => model.setTabText(tab.path, text)}
            language={toCodeLanguage(languageFor(extName(tab.name)))}
            onSave={() => model.saveTab(tab.path)}
          />
        {/if}
      {:else}
        <Preview {tab} />
      {/if}
    </div>
  {/if}
</section>

<style>
  .pane {
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 0;
    border-left: 1px solid var(--brand-line);
    background: var(--panel);
  }
  .tabs {
    display: flex;
    gap: 0;
    overflow-x: auto;
    border-bottom: 1px solid var(--brand-line);
    background: var(--panel);
  }
  .tab {
    display: flex;
    align-items: center;
    gap: var(--sp-1);
    padding-right: var(--sp-1);
    border-right: 1px solid var(--brand-line);
  }
  .tab.active {
    background: var(--panel);
  }
  .tab-name {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    height: 34px;
    padding: 0 var(--sp-2) 0 var(--sp-3);
    border: 0;
    background: none;
    color: var(--text-muted);
    font: inherit;
    font-size: var(--fs-sm);
    white-space: nowrap;
  }
  .tab.active .tab-name {
    color: var(--text);
  }
  .tab-name:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .label {
    max-width: 180px;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .dirty {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--brand);
  }
  .bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--sp-2);
    padding: var(--sp-2) var(--sp-3);
    border-bottom: 1px solid var(--brand-line);
  }
  .path {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: var(--text-muted);
    font-family: var(--mono);
    font-size: var(--fs-sm);
    min-width: 0;
  }
  .actions {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
  }
  .body {
    flex: 1;
    min-height: 0;
    overflow: hidden;
  }
  .status {
    padding: var(--sp-4);
    color: var(--text-muted);
  }
  .status.error {
    color: var(--bad);
  }
</style>
