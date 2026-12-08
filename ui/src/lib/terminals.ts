import { Terminal, type ITheme } from '@xterm/xterm';
import '@xterm/xterm/css/xterm.css';
import { FitAddon } from '@xterm/addon-fit';
import { WebLinksAddon } from '@xterm/addon-web-links';
import { handleUnauthorized } from './api';
import { toast } from './stores/toasts.svelte';
import type { ToastKind } from './types';
import { openWs, type WsHandle, type WsHandlers } from './ws';

// ============================
// Config
// ============================

export const THEME_ATTRIBUTE = 'data-theme';
export const DARK_SCHEME_QUERY = '(prefers-color-scheme: dark)';
export const ANSI_THEME_KEYS = [
  'black',
  'red',
  'green',
  'yellow',
  'blue',
  'magenta',
  'cyan',
  'white',
  'brightBlack',
  'brightRed',
  'brightGreen',
  'brightYellow',
  'brightBlue',
  'brightMagenta',
  'brightCyan',
  'brightWhite',
] as const;
export const MAX_SESSIONS = 8;
export const SCROLLBACK_LINES = 10000;
export const DEFAULT_COLS = 80;
export const DEFAULT_ROWS = 24;
export const DEFAULT_FONT_SIZE = 14;
export const MIN_FONT_SIZE = 10;
export const MAX_FONT_SIZE = 24;
export const FONT_SIZE_KEY = 'saig.terminal.fontSize';
export const NERD_FONT_FAMILY = 'Symbols Nerd Font Mono';
export const FONT_LOAD_TIMEOUT_MS = 2000;
export const TERMINAL_PATH = '/ws/terminal';
export const CLOSE_UNAUTHORIZED = 4401;
export const CLOSE_FORBIDDEN = 4403;
export const CLOSE_TOO_MANY = 1013;
export const ZOOM_STEPS: Record<string, number> = { '+': 1, '=': 1, '-': -1 };
export const ZOOM_RESET_KEY = '0';

// ============================
// Types
// ============================

export interface TermSize {
  cols: number;
  rows: number;
}

export interface TermView {
  host: HTMLElement;
  readonly cols: number;
  readonly rows: number;
  write: (data: Uint8Array) => void;
  clear: () => void;
  fit: () => void;
  focus: () => void;
  setFontSize: (size: number) => void;
  onData: (handler: (data: string) => void) => void;
  onResize: (handler: (size: TermSize) => void) => void;
  onKey: (handler: (event: KeyboardEvent) => boolean) => void;
  dispose: () => void;
}

export type SessionStatus = { kind: 'live' } | { kind: 'ended'; code: number } | { kind: 'forbidden' };

export interface ShellSession {
  id: number;
  title: string;
  status: SessionStatus;
  view: TermView;
}

export interface StoreSnapshot {
  sessions: ShellSession[];
  activeId: number | null;
  fontSize: number;
}

export interface StoreDeps {
  createView: (fontSize: number) => TermView;
  connect: (path: string, handlers: WsHandlers) => WsHandle;
  notify: (text: string, kind: ToastKind) => void;
  onUnauthorized: () => void;
  loadFontSize: () => number;
  saveFontSize: (size: number) => void;
}

export interface TerminalStore {
  subscribe: (listener: (snapshot: StoreSnapshot) => void) => () => void;
  snapshot: () => StoreSnapshot;
  add: (cwd?: string) => ShellSession | null;
  close: (id: number) => void;
  restart: (id: number) => void;
  rename: (id: number, title: string) => void;
  activate: (id: number) => void;
  setFontSize: (size: number) => void;
}

interface Link {
  session: ShellSession;
  socket: WsHandle | null;
  open: boolean;
  generation: number;
}

interface ExitMessage {
  type: 'exit';
  code: number;
}

// ============================
// State
// ============================

const liveTerms = new Set<Terminal>();

// ============================
// Helpers
// ============================

export function xtermTheme(read: (name: string) => string): ITheme {
  const ansi = Object.fromEntries(ANSI_THEME_KEYS.map((key, index) => [key, read(`--ansi-${index}`)]));
  return {
    background: read('--term-bg'),
    foreground: read('--term-fg'),
    cursor: read('--brand'),
    cursorAccent: read('--term-bg'),
    selectionBackground: read('--term-selection'),
    ...ansi,
  };
}

function readCssVar(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function applyXtermTheme(): void {
  const theme = xtermTheme(readCssVar);
  liveTerms.forEach((term) => {
    term.options.theme = theme;
  });
}

export function cdCommand(cwd: string): string {
  return `cd '${cwd.replace(/'/g, `'\\''`)}'\r`;
}

export function clampFontSize(size: number): number {
  return Math.min(MAX_FONT_SIZE, Math.max(MIN_FONT_SIZE, size));
}

export function parseFontSize(raw: string | null): number {
  const size = Number(raw);
  return raw === null || !Number.isFinite(size) ? DEFAULT_FONT_SIZE : clampFontSize(size);
}

function isExit(message: unknown): message is ExitMessage {
  return typeof message === 'object' && message !== null && (message as ExitMessage).type === 'exit';
}

export function terminalFontFamily(): string {
  return `${readCssVar('--mono')}, "${NERD_FONT_FAMILY}"`;
}

export async function loadTerminalFont(): Promise<void> {
  const timeout = new Promise<void>((resolve) => setTimeout(resolve, FONT_LOAD_TIMEOUT_MS));
  const load = document.fonts.load(`14px "${NERD_FONT_FAMILY}"`).then(() => undefined);
  await Promise.race([load, timeout]);
}

export function createXtermView(fontSize: number): TermView {
  const term = new Terminal({
    fontFamily: terminalFontFamily(),
    fontSize,
    scrollback: SCROLLBACK_LINES,
    cursorBlink: true,
    theme: xtermTheme(readCssVar),
  });
  liveTerms.add(term);
  const fit = new FitAddon();
  term.loadAddon(fit);
  term.loadAddon(new WebLinksAddon());
  const host = document.createElement('div');
  host.className = 'term-host';
  term.open(host);
  let keyHandler: (event: KeyboardEvent) => boolean = () => true;
  term.attachCustomKeyEventHandler((event) => keyHandler(event));

  return {
    host,
    get cols() {
      return term.cols;
    },
    get rows() {
      return term.rows;
    },
    write: (data) => term.write(data),
    clear: () => term.reset(),
    fit: () => fit.fit(),
    focus: () => term.focus(),
    setFontSize: (size) => {
      term.options.fontSize = size;
      fit.fit();
    },
    onData: (handler) => {
      term.onData(handler);
    },
    onResize: (handler) => {
      term.onResize(handler);
    },
    onKey: (handler) => {
      keyHandler = handler;
    },
    dispose: () => {
      liveTerms.delete(term);
      term.dispose();
      host.remove();
    },
  };
}

// ============================
// Main logic
// ============================

export function watchTerminalTheme(): () => void {
  const observer = new MutationObserver(applyXtermTheme);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: [THEME_ATTRIBUTE] });
  const query = window.matchMedia(DARK_SCHEME_QUERY);
  query.addEventListener('change', applyXtermTheme);
  return () => {
    observer.disconnect();
    query.removeEventListener('change', applyXtermTheme);
  };
}

export function createTerminalStore(deps: StoreDeps): TerminalStore {
  const links = new Map<number, Link>();
  const listeners = new Set<(snapshot: StoreSnapshot) => void>();
  let nextId = 1;
  let activeId: number | null = null;
  let fontSize = deps.loadFontSize();

  const snapshot = (): StoreSnapshot => ({
    sessions: [...links.values()].map((link) => ({ ...link.session })),
    activeId,
    fontSize,
  });

  const emit = (): void => {
    const current = snapshot();
    listeners.forEach((listener) => listener(current));
  };

  const send = (link: Link, data: unknown): void => {
    if (link.open) link.socket?.send(data);
  };

  const sendResize = (link: Link): void => {
    const { cols, rows } = link.session.view;
    send(link, { type: 'resize', cols, rows });
  };

  const handleMessage = (link: Link, message: unknown): void => {
    if (!isExit(message)) return;
    link.session.status = { kind: 'ended', code: message.code };
    emit();
  };

  const remove = (id: number): void => {
    const link = links.get(id);
    if (!link) return;
    links.delete(id);
    link.socket?.close();
    link.session.view.dispose();
    if (activeId === id) activeId = links.size ? ([...links.keys()].pop() ?? null) : null;
    emit();
  };

  const handleClose = (link: Link, event: CloseEvent): void => {
    const id = link.session.id;
    if (!links.has(id)) return;
    link.open = false;
    if (event.code === CLOSE_UNAUTHORIZED) {
      remove(id);
      deps.onUnauthorized();
      return;
    }
    if (event.code === CLOSE_TOO_MANY) {
      deps.notify('Too many shells open. Close one first.', 'warn');
      remove(id);
      return;
    }
    if (event.code === CLOSE_FORBIDDEN) link.session.status = { kind: 'forbidden' };
    else if (link.session.status.kind === 'live') link.session.status = { kind: 'ended', code: event.code };
    emit();
  };

  const connect = (link: Link, cwd?: string): void => {
    const { cols, rows } = link.session.view;
    const generation = ++link.generation;
    const isCurrent = (): boolean => generation === link.generation;
    link.open = false;
    link.socket = deps.connect(`${TERMINAL_PATH}?cols=${cols}&rows=${rows}`, {
      onOpen: () => {
        if (!isCurrent()) return;
        link.open = true;
        if (cwd) send(link, { type: 'input', data: cdCommand(cwd) });
        sendResize(link);
      },
      onBinary: (buffer) => {
        if (isCurrent()) link.session.view.write(new Uint8Array(buffer));
      },
      onMessage: (message) => {
        if (isCurrent()) handleMessage(link, message);
      },
      onClose: (event) => {
        if (isCurrent()) handleClose(link, event);
      },
    });
  };

  const handleKey = (event: KeyboardEvent): boolean => {
    if (event.type !== 'keydown' || !(event.ctrlKey || event.metaKey)) return true;
    if (event.key in ZOOM_STEPS) {
      setFontSize(fontSize + ZOOM_STEPS[event.key]);
      return false;
    }
    if (event.key === ZOOM_RESET_KEY) {
      setFontSize(DEFAULT_FONT_SIZE);
      return false;
    }
    return true;
  };

  const wire = (link: Link): void => {
    const { view } = link.session;
    view.onData((data) => send(link, { type: 'input', data }));
    view.onResize(({ cols, rows }) => send(link, { type: 'resize', cols, rows }));
    view.onKey(handleKey);
  };

  function setFontSize(size: number): void {
    const next = clampFontSize(size);
    if (next === fontSize) return;
    fontSize = next;
    deps.saveFontSize(next);
    links.forEach((link) => link.session.view.setFontSize(next));
    emit();
  }

  const add = (cwd?: string): ShellSession | null => {
    if (links.size >= MAX_SESSIONS) return null;
    const id = nextId++;
    const view = deps.createView(fontSize);
    const link: Link = {
      session: { id, title: `shell ${id}`, status: { kind: 'live' }, view },
      socket: null,
      open: false,
      generation: 0,
    };
    links.set(id, link);
    wire(link);
    connect(link, cwd);
    activeId = id;
    emit();
    return { ...link.session };
  };

  const restart = (id: number): void => {
    const link = links.get(id);
    if (!link) return;
    link.socket?.close();
    link.session.view.clear();
    link.session.status = { kind: 'live' };
    connect(link);
    emit();
  };

  const rename = (id: number, title: string): void => {
    const link = links.get(id);
    const trimmed = title.trim();
    if (!link || trimmed === '') return;
    link.session.title = trimmed;
    emit();
  };

  const activate = (id: number): void => {
    if (!links.has(id)) return;
    activeId = id;
    emit();
  };

  return {
    subscribe: (listener) => {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    snapshot,
    add,
    close: remove,
    restart,
    rename,
    activate,
    setFontSize,
  };
}

const browserDeps: StoreDeps = {
  createView: createXtermView,
  connect: (path, handlers) => openWs(path, { ...handlers, reconnect: false }),
  notify: (text, kind) => {
    toast(text, kind);
  },
  onUnauthorized: handleUnauthorized,
  loadFontSize: () => parseFontSize(localStorage.getItem(FONT_SIZE_KEY)),
  saveFontSize: (size) => localStorage.setItem(FONT_SIZE_KEY, String(size)),
};

export const terminals = createTerminalStore(browserDeps);
