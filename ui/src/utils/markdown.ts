import DOMPurify from 'dompurify';
import { Marked } from 'marked';
import { githubAlerts } from '$lib/components/markdown/alerts';

// ============================
// Config
// ============================

export const HEADING_SELECTOR = 'h1, h2, h3, h4, h5, h6';
export const ANCHOR_CLASS = 'heading-anchor';
export const CODE_BLOCK_CLASS = 'code-block';
export const COPY_SLOT_CLASS = 'copy-slot';
const FALLBACK_ID = 'section';

// ============================
// Types
// ============================

export type LinkRewriter = (href: string) => string;

// ============================
// Helpers
// ============================

const keepHref: LinkRewriter = (href) => href;
const parser = new Marked(githubAlerts());

export function slugify(text: string): string {
  const slug = text
    .toLowerCase()
    .trim()
    .replace(/[^\p{L}\p{N}]+/gu, '-')
    .replace(/^-+|-+$/g, '');
  return slug || FALLBACK_ID;
}

export function uniqueId(base: string, used: Set<string>): string {
  let candidate = base;
  for (let n = 2; used.has(candidate); n++) candidate = `${base}-${n}`;
  used.add(candidate);
  return candidate;
}

function rewriteLinks(doc: Document, rewriteLink: LinkRewriter): void {
  doc.querySelectorAll('a[href]').forEach((link) => {
    link.setAttribute('href', rewriteLink(link.getAttribute('href') ?? ''));
  });
}

function addHeadingIds(doc: Document): void {
  const used = new Set<string>();
  doc.querySelectorAll(HEADING_SELECTOR).forEach((heading) => {
    const id = uniqueId(slugify(heading.textContent ?? ''), used);
    heading.id = id;
    const anchor = doc.createElement('a');
    anchor.className = ANCHOR_CLASS;
    anchor.href = `#${id}`;
    anchor.textContent = '#';
    anchor.setAttribute('aria-label', `Link to ${heading.textContent ?? id}`);
    heading.append(anchor);
  });
}

function wrapCodeBlocks(doc: Document): void {
  doc.querySelectorAll('pre').forEach((pre) => {
    const wrapper = doc.createElement('div');
    wrapper.className = CODE_BLOCK_CLASS;
    const slot = doc.createElement('span');
    slot.className = COPY_SLOT_CLASS;
    pre.replaceWith(wrapper);
    wrapper.append(pre, slot);
  });
}

// ============================
// Main logic
// ============================

export function renderMarkdown(source: string, rewriteLink: LinkRewriter = keepHref): string {
  const html = parser.parse(source, { async: false });
  const clean = DOMPurify.sanitize(html);
  const doc = new DOMParser().parseFromString(clean, 'text/html');
  rewriteLinks(doc, rewriteLink);
  addHeadingIds(doc);
  wrapCodeBlocks(doc);
  return doc.body.innerHTML;
}
