<script lang="ts">
  import { downloadUrl } from '$lib/api/files';
  import CodeBlock from '$lib/components/CodeBlock.svelte';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import { renderMarkdown, tryParseNotebook } from './notebook';
  import type { EditorTab } from './model.svelte';

  // ============================
  // Types
  // ============================
  interface Props {
    tab: EditorTab;
  }

  // ============================
  // State
  // ============================
  let { tab }: Props = $props();
  const notebook = $derived(tab.kind === 'notebook' ? tryParseNotebook(tab.text) : null);
  const markdownHtml = $derived(tab.kind === 'markdown' ? renderMarkdown(tab.text) : '');
</script>

{#if tab.error}
  <EmptyState title="Cannot preview this file" text={tab.error} />
{:else if tab.kind === 'image'}
  <div class="image"><img src={downloadUrl(tab.path)} alt={tab.name} /></div>
{:else if tab.loading}
  <p class="status">Loading…</p>
{:else if notebook?.error}
  <EmptyState title="Notebook could not be read" text={notebook.error} />
{:else if notebook}
  <div class="notebook">
    {#each notebook.cells as cell, i (i)}
      <section class="cell {cell.kind}">
        {#if cell.kind === 'markdown'}
          <div class="md">{@html renderMarkdown(cell.source)}</div>
        {:else}
          <CodeBlock text={cell.source} language="python" />
        {/if}
        {#each cell.outputs as output, j (j)}
          {#if output.kind === 'image'}
            <img class="out-image" src="data:{output.mime};base64,{output.data}" alt="Cell output {i + 1}" />
          {:else}
            <pre class="out" class:error={output.kind === 'error'}>{output.text}</pre>
          {/if}
        {/each}
      </section>
    {/each}
  </div>
{:else}
  <article class="md doc">{@html markdownHtml}</article>
{/if}

<style>
  .image {
    display: flex;
    justify-content: center;
    padding: var(--sp-5);
    overflow: auto;
    height: 100%;
    box-sizing: border-box;
  }
  .image img {
    max-width: 100%;
    height: auto;
  }
  .status {
    padding: var(--sp-5);
    color: var(--text-muted);
  }
  .notebook {
    display: flex;
    flex-direction: column;
    gap: var(--sp-4);
    padding: var(--sp-4);
    overflow: auto;
    height: 100%;
    box-sizing: border-box;
  }
  .cell {
    display: flex;
    flex-direction: column;
    gap: var(--sp-2);
  }
  .out {
    margin: 0;
    padding: var(--sp-3);
    overflow: auto;
    background: var(--term-bg);
    color: var(--text);
    border-radius: var(--r-input);
    font-family: var(--mono);
    font-size: var(--fs-sm);
  }
  .out {
    background: var(--brand-wash);
  }
  .out.error {
    color: var(--bad);
  }
  .out-image {
    max-width: 100%;
    height: auto;
  }
  .md {
    max-width: 760px;
    line-height: var(--lh);
  }
  .doc {
    padding: var(--sp-5);
  }
  .md :global(pre) {
    overflow: auto;
    padding: var(--sp-3);
    background: var(--brand-wash);
    border-radius: var(--r-input);
  }
  .md :global(img) {
    max-width: 100%;
  }
</style>
