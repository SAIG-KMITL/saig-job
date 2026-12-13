// ============================
// Config
// ============================

const ENV_KEY_RE = /^[A-Za-z_][A-Za-z0-9_]*$/;
const MOUNT_MODES: readonly string[] = ['ro', 'rw'];
const COMMENT_PREFIX = '#';
const ENV_SEPARATOR = '=';
const MOUNT_SEPARATOR = ':';

// ============================
// Types
// ============================

export interface LineError {
  line: number;
  message: string;
}

export interface ParsedEnv {
  env: Record<string, string>;
  errors: LineError[];
}

export interface ParsedMounts {
  mounts: string[];
  errors: LineError[];
}

interface Line {
  line: number;
  text: string;
}

// ============================
// Helpers
// ============================

function contentLines(text: string): Line[] {
  return text
    .split('\n')
    .map((raw, index) => ({ line: index + 1, text: raw.trim() }))
    .filter((item) => item.text !== '' && !item.text.startsWith(COMMENT_PREFIX));
}

function envPair(text: string): [string, string] | string {
  const index = text.indexOf(ENV_SEPARATOR);
  if (index < 0) return 'expected KEY=value';
  const key = text.slice(0, index).trim();
  if (!ENV_KEY_RE.test(key)) return `"${key}" is not a valid name; use letters, digits and _`;
  return [key, text.slice(index + 1).trim()];
}

function mountProblem(text: string): string {
  const parts = text.split(MOUNT_SEPARATOR);
  const [source, target, mode] = parts;
  if (parts.length < 2 || parts.length > 3) return 'expected name:/path or name:/path:ro';
  if (!source || !target) return 'expected name:/path or name:/path:ro';
  if (mode !== undefined && !MOUNT_MODES.includes(mode)) return `"${mode}" is not ro or rw`;
  return '';
}

// ============================
// Main logic
// ============================

export function parseEnvText(text: string): ParsedEnv {
  const env: Record<string, string> = {};
  const errors: LineError[] = [];
  for (const { line, text: content } of contentLines(text)) {
    const pair = envPair(content);
    if (typeof pair === 'string') {
      errors.push({ line, message: pair });
    } else {
      env[pair[0]] = pair[1];
    }
  }
  return { env, errors };
}

export function formatEnvText(env: Record<string, string>): string {
  return Object.entries(env)
    .map(([key, value]) => `${key}${ENV_SEPARATOR}${String(value)}`)
    .join('\n');
}

export function parseMountText(text: string): ParsedMounts {
  const mounts: string[] = [];
  const errors: LineError[] = [];
  for (const { line, text: content } of contentLines(text)) {
    const problem = mountProblem(content);
    if (problem) {
      errors.push({ line, message: problem });
    } else {
      mounts.push(content);
    }
  }
  return { mounts, errors };
}

export function formatMountText(mounts: string[]): string {
  return mounts.join('\n');
}
