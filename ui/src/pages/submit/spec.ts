import { parse, stringify } from 'yaml';
import { formatEnvText, formatMountText, parseEnvText, parseMountText } from '$lib/utils/envText';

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
const NOTEBOOK_PATH_RE = /^\S+\.ipynb$/;
const DEFAULT_VRAM_GB = '4';
const FALLBACK_CPU_MAX = 16;
const FALLBACK_MEM_MAX_GB = 64;

// ============================
// Types
// ============================

export type RunKind = 'command' | 'notebook';

export interface SubmitForm {
  kind: RunKind;
  command: string;
  notebook: string;
  name: string;
  workdir: string;
  vram: string;
  cpus: number | null;
  mem: number | null;
  timeoutS: number | null;
  env: string;
  mounts: string;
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
  defaults: { cpus: number; mem_gb: number; timeout_s: number };
  host: { cpus: number | null; mem_gb: number | null };
}

export interface SliderMax {
  cpus: number;
  memGb: number;
}

export interface ServerDefaultHints {
  cpus: string;
  mem: string;
  time: string;
}

export interface Prefill {
  workdir?: string;
  command?: string;
  notebook?: string;
  job?: string;
}

// ============================
// Helpers
// ============================

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function numberOrUndefined(text: string): number | undefined {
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

export function formatLongDuration(seconds: number): string {
  const hours = Math.floor(seconds / SECONDS_PER_HOUR);
  const minutes = Math.floor((seconds % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE);
  const parts = [hours > 0 ? `${hours} h` : '', minutes > 0 || hours === 0 ? `${minutes} min` : ''];
  return parts.filter(Boolean).join(' ');
}

export function folderName(path: string): string {
  const trimmed = path.replace(/\/+$/, '');
  return trimmed.slice(trimmed.lastIndexOf('/') + 1);
}

export function isNotebookPath(text: string): boolean {
  return NOTEBOOK_PATH_RE.test(text.trim());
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
    vram: DEFAULT_VRAM_GB,
    cpus: null,
    mem: null,
    timeoutS: null,
    env: '',
    mounts: '',
  };
}

function envOrUndefined(text: string): Record<string, string> | undefined {
  const env = parseEnvText(text).env;
  return Object.keys(env).length > 0 ? env : undefined;
}

function mountsOrUndefined(text: string): string[] | undefined {
  const mounts = parseMountText(text).mounts;
  return mounts.length > 0 ? mounts : undefined;
}

function runTargetFromForm(form: SubmitForm): Pick<JobSpec, 'command' | 'notebook'> {
  if (form.kind === 'notebook') return { notebook: form.notebook.trim() };
  return { command: form.command.trim() || undefined };
}

export function formToSpec(form: SubmitForm): JobSpec {
  return dropUndefined({
    name: form.name.trim() || undefined,
    ...runTargetFromForm(form),
    vram: numberOrUndefined(form.vram),
    cpus: form.cpus ?? undefined,
    mem: form.mem ?? undefined,
    timeout: form.timeoutS === null ? undefined : formatTimeout(form.timeoutS),
    mounts: mountsOrUndefined(form.mounts),
    env: envOrUndefined(form.env),
  });
}

export function specToForm(spec: JobSpec, workdir: string): SubmitForm {
  return {
    kind: spec.notebook === undefined ? 'command' : 'notebook',
    command: textOf(spec.command),
    notebook: textOf(spec.notebook),
    name: textOf(spec.name),
    workdir,
    vram: textOf(spec.vram),
    cpus: spec.cpus ?? null,
    mem: spec.mem ?? null,
    timeoutS: spec.timeout === undefined ? null : parseTimeout(spec.timeout),
    env: formatEnvText(spec.env ?? {}),
    mounts: formatMountText(spec.mounts ?? []),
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
  const job = query.get('job') ?? undefined;
  if (notebook === undefined || workdir !== undefined || !notebook.includes('/')) {
    return { workdir, command, notebook, job };
  }
  const split = splitNotebookPath(notebook);
  return { workdir: split.workdir, command, notebook: split.notebook, job };
}

export function sliderMax(limits: SubmitLimits | null): SliderMax {
  return {
    cpus: limits?.host.cpus ?? FALLBACK_CPU_MAX,
    memGb: limits?.host.mem_gb ?? FALLBACK_MEM_MAX_GB,
  };
}

export function serverDefaultHints(limits: SubmitLimits): ServerDefaultHints {
  const { cpus, mem_gb, timeout_s } = limits.defaults;
  return {
    cpus: `${cpus} ${cpus === 1 ? 'CPU' : 'CPUs'}`,
    mem: `${mem_gb} GB`,
    time: formatLongDuration(timeout_s),
  };
}
