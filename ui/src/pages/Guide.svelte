<script lang="ts">
  import type { PageProps } from '$lib/types';
  import EmptyState from '$lib/components/EmptyState.svelte';
  import Input from '$lib/components/Input.svelte';
  import Markdown from '$lib/components/Markdown.svelte';
  import { rewriteDocLink } from './guide/links';
  import QuickTour from './guide/QuickTour.svelte';
  import {
    fetchDocMarkdown,
    fetchDocPages,
    TOUR_PAGE,
    TOUR_SLUG,
    tourText,
    type DocContents,
    type DocPage,
  } from './guide/docs';
  import { filterPages } from './guide/search';

  // ============================
  // Config
  // ============================

  const PAGE_NOT_LOADED = 'Could not load this page.';
  const LIST_NOT_LOADED = 'Could not load the guide.';

  let { params }: PageProps = $props();

  // ============================
  // State
  // ============================

  let pages = $state<DocPage[]>([]);
  let listFailed = $state(false);
  let query = $state('');
  let contents = $state<DocContents>({ [TOUR_SLUG]: tourText() });
  const requested = new Set<string>();

  const slug = $derived(params.slug ?? TOUR_SLUG);
  const allPages = $derived([TOUR_PAGE, ...pages]);
  const visible = $derived(filterPages(allPages, query, contents));
  const article = $derived(contents[slug]);

  // ============================
  // Helpers
  // ============================

  function ensureDoc(docSlug: string): void {
    if (docSlug === TOUR_SLUG || requested.has(docSlug)) return;
    requested.add(docSlug);
    fetchDocMarkdown(docSlug)
      .then((markdown) => (contents[docSlug] = markdown))
      .catch(() => (contents[docSlug] = null));
  }

  async function loadPages(): Promise<void> {
    try {
      pages = await fetchDocPages();
    } catch {
      listFailed = true;
    }
  }

  // ============================
  // Entry point
  // ============================

  $effect(() => {
    void loadPages();
  });

  $effect(() => {
    ensureDoc(slug);
  });

  $effect(() => {
    if (query.trim() === '') return;
    pages.forEach((page) => ensureDoc(page.slug));
  });
</script>

<div class="guide">
  <aside class="nav" aria-label="Guide pages">
    <Input bind:value={query} type="search" placeholder="Search guide" width="100%" />
    {#if listFailed}
      <p class="note">{LIST_NOT_LOADED}</p>
    {:else}
      <ul class="pages">
        {#each visible as page (page.slug)}
          <li>
            <a
              href={`#/guide/${page.slug}`}
              class="page"
              class:active={page.slug === slug}
              aria-current={page.slug === slug ? 'page' : undefined}
            >
              {page.title}
            </a>
          </li>
        {:else}
          <li class="note">No pages match.</li>
        {/each}
      </ul>
    {/if}
  </aside>

  <section class="article">
    {#if slug === TOUR_SLUG}
      <h1 class="title">{TOUR_PAGE.title}</h1>
      <QuickTour />
    {:else if article === undefined}
      <p class="note">Loading…</p>
    {:else if article === null}
      <EmptyState title="Page not found" text={PAGE_NOT_LOADED} />
    {:else}
      <Markdown source={article} rewriteLink={rewriteDocLink} />
    {/if}
  </section>
</div>

<style>
  .guide {
    display: grid;
    grid-template-columns: 240px minmax(0, 1fr);
    gap: var(--sp-5);
    align-items: start;
  }
  .nav {
    display: grid;
    gap: var(--sp-3);
    position: sticky;
    top: 0;
  }
  .pages {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: var(--sp-1);
  }
  .page {
    display: block;
    padding: var(--sp-2) var(--sp-3);
    border-radius: var(--r-input);
    color: var(--text-muted);
    text-decoration: none;
  }
  .page:hover {
    background: var(--brand-wash);
    color: var(--text);
  }
  .page.active {
    background: var(--brand-wash);
    color: var(--brand);
  }
  .page:focus-visible {
    box-shadow: 0 0 0 3px var(--brand-subtle);
  }
  .note {
    margin: 0;
    color: var(--text-muted);
    font-size: var(--fs-sm);
  }
  .title {
    font-size: var(--fs-xl);
    margin: 0 0 var(--sp-4);
  }
  .article {
    min-width: 0;
  }
  @media (max-width: 767px) {
    .guide {
      grid-template-columns: minmax(0, 1fr);
    }
    .nav {
      position: static;
    }
  }
</style>
