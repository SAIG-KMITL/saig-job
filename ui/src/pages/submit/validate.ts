import { parseEnvText, parseMountText, type LineError } from '$lib/utils/envText';
import { numberOrUndefined, type SubmitForm } from './spec';

// ============================
// Config
// ============================

export const FIELD_KEYS = ['command', 'notebook', 'workdir', 'vram', 'env', 'mounts'] as const;

export const FIELD_IDS: Record<FieldKey, string> = {
  command: 'submit-command',
  notebook: 'submit-notebook',
  workdir: 'submit-workdir',
  vram: 'submit-vram',
  env: 'submit-env',
  mounts: 'submit-mounts',
};

const SERVER_FIELD_HINTS: [FieldKey, RegExp][] = [
  ['notebook', /notebook/i],
  ['command', /command/i],
  ['vram', /vram/i],
  ['mounts', /mount/i],
  ['env', /env|variable/i],
  ['workdir', /folder|workdir|path/i],
];

const MESSAGE_SEPARATOR = ' · ';
const LINE_PREFIX = 'Line';
const MESSAGES = {
  command: 'Enter a command, like python train.py',
  notebook: 'Enter a notebook path, like train.ipynb',
  workdir: 'Enter a working folder',
  vramEmpty: 'Enter GPU memory in GB',
  vramNotNumber: 'Enter a number of GB',
  vramNotPositive: 'GPU memory must be above 0',
};

// ============================
// Types
// ============================

export type FieldKey = (typeof FIELD_KEYS)[number];
export type FormErrors = Record<FieldKey, string[]>;
export type FieldMessages = Partial<Record<FieldKey, string>>;
export type Touched = Partial<Record<FieldKey, boolean>>;

// ============================
// Helpers
// ============================

function emptyErrors(): FormErrors {
  return { command: [], notebook: [], workdir: [], vram: [], env: [], mounts: [] };
}

function lineMessages(errors: LineError[]): string[] {
  return errors.map((error) => `${LINE_PREFIX} ${error.line}: ${error.message}`);
}

function vramMessages(vram: string, maxVramGb: number | null): string[] {
  if (!vram.trim()) return [MESSAGES.vramEmpty];
  const gb = numberOrUndefined(vram);
  if (gb === undefined) return [MESSAGES.vramNotNumber];
  if (gb <= 0) return [MESSAGES.vramNotPositive];
  if (maxVramGb !== null && gb > maxVramGb) return [`Your limit is ${maxVramGb} GB`];
  return [];
}

function targetMessages(form: SubmitForm): Pick<FormErrors, 'command' | 'notebook'> {
  if (form.kind === 'notebook') {
    return { command: [], notebook: form.notebook.trim() ? [] : [MESSAGES.notebook] };
  }
  return { command: form.command.trim() ? [] : [MESSAGES.command], notebook: [] };
}

// ============================
// Main logic
// ============================

export function formErrors(form: SubmitForm, maxVramGb: number | null): FormErrors {
  return {
    ...targetMessages(form),
    workdir: form.workdir.trim() ? [] : [MESSAGES.workdir],
    vram: vramMessages(form.vram, maxVramGb),
    env: lineMessages(parseEnvText(form.env).errors),
    mounts: lineMessages(parseMountText(form.mounts).errors),
  };
}

export function hasErrors(errors: FormErrors): boolean {
  return FIELD_KEYS.some((key) => errors[key].length > 0);
}

export function firstErrorKey(errors: FormErrors): FieldKey | null {
  return FIELD_KEYS.find((key) => errors[key].length > 0) ?? null;
}

export function visibleErrors(errors: FormErrors, touched: Touched, attempted: boolean): FormErrors {
  const result = emptyErrors();
  for (const key of FIELD_KEYS) {
    result[key] = attempted || touched[key] ? errors[key] : [];
  }
  return result;
}

export function serverErrorField(message: string): FieldKey | null {
  return SERVER_FIELD_HINTS.find(([, pattern]) => pattern.test(message))?.[0] ?? null;
}

export function fieldMessages(shown: FormErrors, serverMessage: string, serverKey: FieldKey | null): FieldMessages {
  const messages: FieldMessages = {};
  for (const key of FIELD_KEYS) {
    if (shown[key].length > 0) messages[key] = shown[key].join(MESSAGE_SEPARATOR);
  }
  if (serverKey !== null && messages[serverKey] === undefined && serverMessage) {
    messages[serverKey] = serverMessage;
  }
  return messages;
}
