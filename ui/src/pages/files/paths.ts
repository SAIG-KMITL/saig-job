// ============================
// Config
// ============================
const FILES_ROUTE = '/files';
const ROOT = '/';
const SHELL_SAFE = /^[\w@%+=:,./-]+$/;

// ============================
// Types
// ============================
export interface Crumb {
  label: string;
  path: string;
}

// ============================
// Helpers
// ============================
export function joinPath(dir: string, name: string): string {
  return dir === ROOT ? `/${name}` : `${dir}/${name}`;
}

export function parentPath(path: string): string {
  const cut = path.lastIndexOf('/');
  return cut <= 0 ? ROOT : path.slice(0, cut);
}

export function baseName(path: string): string {
  return path.slice(path.lastIndexOf('/') + 1);
}

export function extName(name: string): string {
  const dot = name.lastIndexOf('.');
  return dot > 0 ? name.slice(dot).toLowerCase() : '';
}

export function isHiddenName(name: string): boolean {
  return name.startsWith('.');
}

export function uniqueName(name: string, taken: Set<string>): string {
  if (!taken.has(name)) return name;
  const ext = extName(name);
  const stem = ext ? name.slice(0, -ext.length) : name;
  for (let n = 1; ; n++) {
    const candidate = `${stem} (${n})${ext}`;
    if (!taken.has(candidate)) return candidate;
  }
}

export function shellQuote(arg: string): string {
  if (SHELL_SAFE.test(arg)) return arg;
  return `'${arg.replace(/'/g, `'\\''`)}'`;
}

export function crumbsFor(path: string): Crumb[] {
  const parts = path.split('/').filter((part) => part !== '');
  return parts.map((label, i) => ({ label, path: ROOT + parts.slice(0, i + 1).join('/') }));
}

export function filesHref(path: string): string {
  const segments = path.split('/').filter((part) => part !== '');
  return [FILES_ROUTE, ...segments.map((part) => encodeURIComponent(part))].join('/');
}

export function pathFromParam(param: string | undefined, home: string): string {
  return param ? `${ROOT}${param}` : home;
}

export function isInside(path: string, dir: string): boolean {
  return path === dir || path.startsWith(dir === ROOT ? ROOT : `${dir}/`);
}
