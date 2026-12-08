// ============================
// Types
// ============================
export type FileAction =
  | 'open'
  | 'up'
  | 'delete'
  | 'rename'
  | 'copy'
  | 'cut'
  | 'paste'
  | 'selectAll'
  | 'next'
  | 'prev'
  | 'extendNext'
  | 'extendPrev'
  | 'first'
  | 'last'
  | 'clear'
  | 'save';

export interface KeyInput {
  key: string;
  ctrl: boolean;
  shift: boolean;
}

// ============================
// Config
// ============================
const PLAIN_KEYS: Record<string, FileAction> = {
  Enter: 'open',
  Backspace: 'up',
  Delete: 'delete',
  F2: 'rename',
  Home: 'first',
  End: 'last',
  Escape: 'clear',
};

const CTRL_KEYS: Record<string, FileAction> = {
  c: 'copy',
  x: 'cut',
  v: 'paste',
  a: 'selectAll',
  s: 'save',
};

const STEP_KEYS: Record<string, FileAction> = {
  ArrowDown: 'next',
  ArrowRight: 'next',
  ArrowUp: 'prev',
  ArrowLeft: 'prev',
};

// ============================
// Main logic
// ============================
export function actionForKey(input: KeyInput): FileAction | null {
  if (input.ctrl) {
    return CTRL_KEYS[input.key.toLowerCase()] ?? null;
  }
  if (STEP_KEYS[input.key]) {
    return input.shift ? (STEP_KEYS[input.key] === 'next' ? 'extendNext' : 'extendPrev') : STEP_KEYS[input.key];
  }
  return PLAIN_KEYS[input.key] ?? null;
}
