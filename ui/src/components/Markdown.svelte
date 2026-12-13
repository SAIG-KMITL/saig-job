<script lang="ts">
  import { mount, unmount } from 'svelte';
  import { CODE_BLOCK_CLASS, COPY_SLOT_CLASS, renderMarkdown, type LinkRewriter } from '$lib/utils/markdown';
  import { toCodeLanguage } from '$lib/utils/codeLanguages';
  import CopyButton from './CopyButton.svelte';

  // ============================
  // Config
  // ============================

  const IN_PAGE_LINK = 'a[href^="#"]';
  const ROUTE_PREFIX = '#/';
  const LANGUAGE_CLASS_PREFIX = 'language-';

  interface Props {
    source: string;
    rewriteLink?: LinkRewriter;
  }

  let { source, rewriteLink }: Props = $props();

  // ============================
  // State
  // ============================

  let container = $state<HTMLElement | undefined>();
  const html = $derived(renderMarkdown(source, rewriteLink));

  // ============================
  // Helpers
  // ============================

  function codeText(slot: HTMLElement): string {
    return slot.closest(`.${CODE_BLOCK_CLASS}`)?.querySelector('pre')?.textContent ?? '';
  }

  function mountCopyButtons(root: HTMLElement): () => void {
    const mounted = [...root.querySelectorAll<HTMLElement>(`.${COPY_SLOT_CLASS}`)].map((slot) =>
      mount(CopyButton, { target: slot, props: { text: codeText(slot), label: 'Copy code' } }),
    );
    return () => mounted.forEach((component) => void unmount(component));
  }

  function codeLanguageOf(code: HTMLElement): string {
    const className = [...code.classList].find((name) => name.startsWith(LANGUAGE_CLASS_PREFIX)) ?? '';
    return className.slice(LANGUAGE_CLASS_PREFIX.length);
  }

  async function highlightBlocks(root: HTMLElement): Promise<void> {
    const { highlightInto } = await import('$lib/utils/highlight');
    await Promise.all(
      [...root.querySelectorAll<HTMLElement>('pre > code')].map((code) =>
        highlightInto(code, code.textContent ?? '', toCodeLanguage(codeLanguageOf(code))),
      ),
    );
  }

  function scrollToInPageLink(event: Event): void {
    const link = (event.target as Element).closest<HTMLAnchorElement>(IN_PAGE_LINK);
    const href = link?.getAttribute('href') ?? '';
    if (!link || href.startsWith(ROUTE_PREFIX)) return;
    event.preventDefault();
    container?.querySelector(`[id="${href.slice(1)}"]`)?.scrollIntoView({ block: 'start' });
  }

  // ============================
  // Entry point
  // ============================

  $effect(() => {
    if (!container || !html) return;
    void highlightBlocks(container);
  });

  $effect(() => {
    if (!container || !html) return;
    const root = container;
    root.addEventListener('click', scrollToInPageLink);
    const unmountCopy = mountCopyButtons(root);
    return () => {
      root.removeEventListener('click', scrollToInPageLink);
      unmountCopy();
    };
  });
</script>

<article class="markdown" bind:this={container}>
  {@html html}
</article>

<style>
  .markdown {
    max-width: 760px;
    line-height: 1.6;
  }
  .markdown :global(h1) {
    font-size: var(--fs-xl);
    margin: var(--sp-5) 0 var(--sp-3);
  }
  .markdown :global(h2) {
    font-size: var(--fs-xl);
    margin: var(--sp-5) 0 var(--sp-3);
  }
  .markdown :global(h3) {
    font-size: var(--fs-lg);
    margin: var(--sp-4) 0 var(--sp-2);
  }
  .markdown :global(h1),
  .markdown :global(h2),
  .markdown :global(h3) {
    scroll-margin-top: var(--sp-5);
  }
  .markdown :global(p),
  .markdown :global(ul),
  .markdown :global(ol) {
    margin: 0 0 var(--sp-3);
  }
  .markdown :global(p),
  .markdown :global(blockquote) {
    text-align: left;
  }
  .markdown :global(a) {
    color: var(--brand);
  }
  .markdown :global(code) {
    font-family: var(--mono);
    font-size: var(--fs-sm);
    background: var(--brand-wash);
    padding: 1px 4px;
    border-radius: var(--r-item);
  }
  .markdown :global(pre code) {
    background: none;
    padding: 0;
    color: var(--term-fg);
  }
  .markdown :global(table) {
    border-collapse: collapse;
    margin-bottom: var(--sp-3);
  }
  .markdown :global(th),
  .markdown :global(td) {
    border: 1px solid var(--brand-line);
    padding: var(--sp-1) var(--sp-2);
    text-align: left;
  }
  .markdown :global(blockquote) {
    margin: 0 0 var(--sp-3);
    padding-left: var(--sp-3);
    border-left: 3px solid var(--brand-line);
    color: var(--text-muted);
  }
  .markdown :global(.alert) {
    --alert-color: var(--brand);
    margin: 0 0 var(--sp-3);
    padding: 12px 16px;
    border-left: 3px solid var(--alert-color);
    border-radius: 12px;
    background: var(--panel);
    color: var(--text);
  }
  .markdown :global(.alert-note) {
    --alert-color: var(--brand);
  }
  .markdown :global(.alert-tip) {
    --alert-color: var(--ok);
  }
  .markdown :global(.alert-important) {
    --alert-color: #8250df;
  }
  .markdown :global(.alert-warning) {
    --alert-color: var(--warn);
  }
  .markdown :global(.alert-caution) {
    --alert-color: var(--bad-text);
  }
  .markdown :global(.alert-title) {
    display: flex;
    align-items: center;
    gap: var(--sp-2);
    margin-bottom: var(--sp-2);
    color: var(--alert-color);
    font-weight: 600;
  }
  .markdown :global(.alert > :last-child) {
    margin-bottom: 0;
  }
  .markdown :global(.alert-icon) {
    flex: none;
    fill: currentColor;
  }
  .markdown :global(img) {
    max-width: 100%;
  }
  .markdown :global(.heading-anchor) {
    margin-left: var(--sp-2);
    color: var(--text-muted);
    text-decoration: none;
    opacity: 0;
  }
  .markdown :global(h1:hover .heading-anchor),
  .markdown :global(h2:hover .heading-anchor),
  .markdown :global(h3:hover .heading-anchor),
  .markdown :global(.heading-anchor:focus-visible) {
    opacity: 1;
  }
  .markdown :global(.code-block) {
    position: relative;
    margin-bottom: var(--sp-3);
  }
  .markdown :global(.code-block pre) {
    margin: 0;
    padding: var(--sp-3) var(--sp-4);
    overflow: auto;
    font-family: var(--mono);
    font-size: var(--fs-sm);
    background: var(--code-bg);
    color: var(--term-fg);
    border: 1px solid var(--brand-line);
    border-radius: var(--r-input);
  }
  .markdown :global(.copy-slot) {
    position: absolute;
    top: var(--sp-2);
    right: var(--sp-2);
  }
</style>
