// ============================
// Config
// ============================
const SEPARATOR = '/';
const ROOT = '/';

// ============================
// Helpers
// ============================
function expandHome(input: string, home: string): string {
  if (input === '~') return home;
  if (input.startsWith('~/')) return `${home}${input.slice(1)}`;
  return input;
}

function normalize(path: string): string {
  const parts: string[] = [];
  for (const part of path.split(SEPARATOR)) {
    if (part === '' || part === '.') continue;
    if (part === '..') parts.pop();
    else parts.push(part);
  }
  return `${ROOT}${parts.join(SEPARATOR)}`;
}

// ============================
// Main logic
// ============================
export function resolvePath(input: string, cwd: string, home: string): string {
  const expanded = expandHome(input.trim(), home);
  const absolute = expanded.startsWith(SEPARATOR) ? expanded : `${cwd}${SEPARATOR}${expanded}`;
  return normalize(absolute);
}

export function folderText(path: string): string {
  return path === ROOT ? ROOT : `${path}${SEPARATOR}`;
}

export function wrongExtText(ext: string[]): string {
  return `Choose a ${ext.join(' or ')} file.`;
}
