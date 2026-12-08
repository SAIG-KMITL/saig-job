// ============================
// Config
// ============================

const DOC_LINK = /^(?:\.\/)?([\w-]+)\.md(?:#.*)?$/;
const GUIDE_ROUTE = '#/guide/';

// ============================
// Main logic
// ============================

export function rewriteDocLink(href: string): string {
  const match = DOC_LINK.exec(href);
  return match ? `${GUIDE_ROUTE}${match[1]}` : href;
}
