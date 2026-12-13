<script lang="ts">
  import type { CodeLanguage } from '$lib/utils/codeLanguages';
  import CopyButton from './CopyButton.svelte';

  // ============================
  // Types
  // ============================

  interface Props {
    text: string;
    language?: CodeLanguage;
  }

  // ============================
  // State
  // ============================

  let { text, language = 'text' }: Props = $props();
  let codeEl = $state<HTMLElement | undefined>();

  // ============================
  // Entry point
  // ============================

  $effect(() => {
    const target = codeEl;
    if (!target) return;
    target.textContent = text;
    let stale = false;
    void import('$lib/utils/highlight').then(({ highlightInto }) => {
      if (!stale) return highlightInto(target, text, language);
    });
    return () => {
      stale = true;
    };
  });
</script>

<div class="code">
  <pre bind:this={codeEl}></pre>
  <div class="copy"><CopyButton {text} label="Copy code" /></div>
</div>

<style>
  .code {
    position: relative;
    background: var(--code-bg);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
  }
  pre {
    margin: 0;
    padding: var(--sp-3) var(--sp-4);
    overflow: auto;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    color: var(--term-fg);
  }
  .copy {
    position: absolute;
    top: var(--sp-2);
    right: var(--sp-2);
  }
</style>
