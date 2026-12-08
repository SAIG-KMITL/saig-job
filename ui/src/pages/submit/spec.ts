import { parse, stringify } from 'yaml';

// ============================
// Config
// ============================

const SECONDS_PER_MINUTE = 60;
const SECONDS_PER_HOUR = 3600;
const DURATION_RE = /^\s*(\d+)\s*([smh]?)\s*$/;
const DURATION_UNIT_S: Record<string, number> = { '': 1, s: 1, m: SECONDS_PER_MINUTE, h: SECONDS_PER_HOUR };
const SAFE_ARG_RE = /^[A-Za-z0-9_@%+=:,./-]+$/;
const RUN_COMMAND = 'saig-job run';
const SUBMIT_COMMAND = 'saig-job submit';
const MOUNT_MODES = ['ro', 'rw'] as const;
const DEFAULT_MOUNT_MODE: MountMode = 'rw';

// ============================
// Types
// ============================

export type RunKind = 'command' | 'notebook';
export type MountMode = (typeof MOUNT_MODES)[number];

export interface EnvRow {
  key: string;
  value: string;
}

export interface MountRow {
  source: string;
  target: string;
  mode: MountMode;
}

export interface SubmitForm {
  kind: RunKind;
  command: string;
  notebook: string;
  name: string;
  workdir: string;
  vram: string;
  cpus: string;
  mem: string;
  timeoutHours: string;
  timeoutMinutes: string;
  env: EnvRow[];
  mounts: MountRow[];
}

export interface JobSpec {
  name?: string;
  command?: string;
  notebook?: string;
  vram?: number;
  cpus?: number;
  mem?: number;
  timeout?: string;
  mounts?: string[];
  env?: Record<string, string>;
}

export interface JobRow {
  name?: string | null;
  command?: string | string[] | null;
  notebook?: string | null;
  vram?: number | null;
  cpus?: number | null;
  mem_gb?: number | null;
  timeout_s?: number | null;
  mounts?: string[] | null;
  env?: Record<string, string> | null;
  workdir?: string | null;
}

export interface SubmitLimits {
  limits: { max_running: number; max_queued: number; max_vram_gb: number; max_timeout_s: number };
  used: { queued: number; running: number };
}

export interface Prefill {
  workdir?: string;
  command?: string;
  notebook?: string;
}

// ============================
// Helpers
// ============================

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function numberOrUndefined(text: string): number | undefined {
  const trimmed = text.trim();
  if (!trimmed) return undefined;
  const value = Number(trimmed);
  return Number.isFinite(value) ? value : undefined;
}

function textOf(value: number | string | undefined | null): string {
  return value === undefined || value === null ? '' : String(value);
}

function dropUndefined<T extends object>(value: T): Partial<T> {
  return Object.fromEntries(Object.entries(value).filter(([, item]) => item !== undefined)) as Partial<T>;
}

export function shellQuote(value: string): string {
  if (SAFE_ARG_RE.test(value)) return value;
  return `'${value.replace(/'/g, `'\\''`)}'`;
}

export function formatTimeout(seconds: number): string {
  if (seconds % SECONDS_PER_HOUR === 0) return `${seconds / SECONDS_PER_HOUR}h`;
  if (seconds % SECONDS_PER_MINUTE === 0) return `${seconds / SECONDS_PER_MINUTE}m`;
  return `${seconds}s`;
}

export function parseTimeout(text: string): number | null {
  const match = DURATION_RE.exec(text);
  if (match === null) return null;
  const seconds = Number(match[1]) * DURATION_UNIT_S[match[2]];
  return seconds > 0 ? seconds : null;
}

export function formatMount(row: MountRow): string {
  const base = `${row.source}:${row.target}`;
  return row.mode === 'ro' ? `${base}:ro` : base;
}

export function parseMount(text: string): MountRow {
  const parts = text.split(':');
  const last = parts[parts.length - 1] as MountMode;
  const hasMode = parts.length > 2 && (MOUNT_MODES as readonly string[]).includes(last);
  const fields = hasMode ? parts.slice(0, -1) : parts;
  return {
    source: fields[0] ?? '',
    target: fields.slice(1).join(':'),
    mode: hasMode ? last : DEFAULT_MOUNT_MODE,
  };
}

function envFromRows(rows: EnvRow[]): Record<string, string> {
  return Object.fromEntries(
    rows.filter((row) => row.key.trim()).map((row) => [row.key.trim(), row.value]),
  );
}

function timeoutFromForm(form: SubmitForm): string | undefined {
  const hours = numberOrUndefined(form.timeoutHours);
  const minutes = numberOrUndefined(form.timeoutMinutes);
  if (hours === undefined && minutes === undefined) return undefined;
  return formatTimeout((hours ?? 0) * SECONDS_PER_HOUR + (minutes ?? 0) * SECONDS_PER_MINUTE);
}

function runTargetFromForm(form: SubmitForm): Pick<JobSpec, 'command' | 'notebook'> {
  if (form.kind === 'notebook') return { notebook: form.notebook.trim() };
  return { command: form.command.trim() };
}

function runFlags(spec: JobSpec): string[] {
  const flags: string[] = [];
  if (spec.vram !== undefined) flags.push('--vram', String(spec.vram));
  if (spec.name !== undefined) flags.push('--name', shellQuote(spec.name));
  if (spec.cpus !== undefined) flags.push('--cpus', String(spec.cpus));
  if (spec.mem !== undefined) flags.push('--mem', String(spec.mem));
  if (spec.timeout !== undefined) flags.push('--timeout', shellQuote(spec.timeout));
  for (const mount of spec.mounts ?? []) flags.push('--mount', shellQuote(mount));
  for (const [key, value] of Object.entries(spec.env ?? {})) {
    flags.push('--env', shellQuote(`${key}=${value}`));
  }
  return flags;
}

// ============================
// Main logic
// ============================

export function emptyForm(workdir: string): SubmitForm {
  return {
    kind: 'command',
    command: '',
    notebook: '',
    name: '',
    workdir,
    vram: '',
    cpus: '',
    mem: '',
    timeoutHours: '',
    timeoutMinutes: '',
    env: [],
    mounts: [],
  };
}

function mountsFromForm(rows: MountRow[]): string[] | undefined {
  const mounts = rows.filter((row) => row.source.trim() && row.target.trim()).map(formatMount);
  return mounts.length > 0 ? mounts : undefined;
}

function envOrUndefined(rows: EnvRow[]): Record<string, string> | undefined {
  const env = envFromRows(rows);
  return Object.keys(env).length > 0 ? env : undefined;
}

export function formToSpec(form: SubmitForm): JobSpec {
  return dropUndefined({
    name: form.name.trim() || undefined,
    ...runTargetFromForm(form),
    vram: numberOrUndefined(form.vram),
    cpus: numberOrUndefined(form.cpus),
    mem: numberOrUndefined(form.mem),
    timeout: timeoutFromForm(form),
    mounts: mountsFromForm(form.mounts),
    env: envOrUndefined(form.env),
  });
}

export function specToForm(spec: JobSpec, workdir: string): SubmitForm {
  const seconds = spec.timeout === undefined ? null : parseTimeout(spec.timeout);
  return {
    kind: spec.notebook === undefined ? 'command' : 'notebook',
    command: textOf(spec.command),
    notebook: textOf(spec.notebook),
    name: textOf(spec.name),
    workdir,
    vram: textOf(spec.vram),
    cpus: textOf(spec.cpus),
    mem: textOf(spec.mem),
    timeoutHours: seconds === null ? '' : String(Math.floor(seconds / SECONDS_PER_HOUR)),
    timeoutMinutes: seconds === null ? '' : String(Math.floor((seconds % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE)),
    env: Object.entries(spec.env ?? {}).map(([key, value]) => ({ key, value })),
    mounts: (spec.mounts ?? []).map(parseMount),
  };
}

export function submitBody(form: SubmitForm): { spec: JobSpec; workdir: string } {
  return { spec: formToSpec(form), workdir: form.workdir.trim() };
}

export function specToYaml(spec: JobSpec): string {
  return stringify(spec);
}

export function formYaml(form: SubmitForm): string {
  return specToYaml(formToSpec(form));
}

export function canonicalYaml(spec: JobSpec): string {
  return specToYaml(formToSpec(specToForm(spec, '')));
}

export function parseSpecYaml(text: string): JobSpec {
  const value = parse(text) as unknown;
  if (!isRecord(value)) throw new Error('the job must be a set of fields, like command: and vram:');
  return value as JobSpec;
}

export function specToCommand(spec: JobSpec): string {
  if (spec.notebook !== undefined) return SUBMIT_COMMAND;
  const parts = [RUN_COMMAND, ...runFlags(spec)];
  if (spec.command !== undefined) parts.push('--', spec.command);
  return parts.join(' ');
}

export function specFromJobRow(row: JobRow): JobSpec {
  return dropUndefined({
    name: row.name ?? undefined,
    command: row.notebook || typeof row.command !== 'string' ? undefined : row.command,
    notebook: row.notebook ?? undefined,
    vram: row.vram ?? undefined,
    cpus: row.cpus ?? undefined,
    mem: row.mem_gb ?? undefined,
    timeout: row.timeout_s === null || row.timeout_s === undefined ? undefined : formatTimeout(row.timeout_s),
    mounts: row.mounts ?? undefined,
    env: row.env ?? undefined,
  });
}

export function splitNotebookPath(path: string): { workdir: string; notebook: string } {
  const index = path.lastIndexOf('/');
  if (index < 0) return { workdir: '', notebook: path };
  return { workdir: path.slice(0, index) || '/', notebook: path.slice(index + 1) };
}

export function prefillFromQuery(query: URLSearchParams): Prefill {
  const workdir = query.get('workdir') ?? undefined;
  const command = query.get('command') ?? undefined;
  const notebook = query.get('notebook') ?? undefined;
  if (notebook === undefined || workdir !== undefined || !notebook.includes('/')) {
    return { workdir, command, notebook };
  }
  const split = splitNotebookPath(notebook);
  return { workdir: split.workdir, command, notebook: split.notebook };
}
