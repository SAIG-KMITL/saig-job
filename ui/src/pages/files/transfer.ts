// ============================
// Config
// ============================
export const DRAG_MIME = 'application/x-saig-paths';
const FILES_ROUTE_PREFIX = '#/files';

// ============================
// Main logic
// ============================
export function encodeDragPaths(paths: string[]): string {
  return JSON.stringify(paths);
}

export function decodeDragPaths(raw: string): string[] {
  try {
    const value: unknown = JSON.parse(raw);
    return Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string') : [];
  } catch {
    return [];
  }
}

export function isInternalDrag(types: readonly string[]): boolean {
  return types.includes(DRAG_MIME);
}

export function isExternalDrag(types: readonly string[]): boolean {
  return types.includes('Files');
}

export function retargetRelPath(relPath: string, targets: Map<string, string | null>): string | null {
  const [root, ...rest] = relPath.split('/');
  const target = targets.get(root);
  if (!target) return null;
  return [target, ...rest].join('/');
}

export function pathFromHref(href: string): string | null {
  if (!href.startsWith(FILES_ROUTE_PREFIX)) return null;
  const rest = href.slice(FILES_ROUTE_PREFIX.length);
  const segments = rest
    .split('/')
    .filter((part) => part !== '')
    .map((part) => decodeURIComponent(part));
  return `/${segments.join('/')}`;
}
