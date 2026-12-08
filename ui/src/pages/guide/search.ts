import type { DocContents, DocPage } from './docs';

// ============================
// Main logic
// ============================

export function filterPages(pages: DocPage[], query: string, contents: DocContents): DocPage[] {
  const needle = query.trim().toLowerCase();
  if (needle === '') return pages;
  return pages.filter((page) => {
    const body = contents[page.slug] ?? '';
    return page.title.toLowerCase().includes(needle) || body.toLowerCase().includes(needle);
  });
}
