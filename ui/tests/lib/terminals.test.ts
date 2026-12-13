import { describe, expect, it, vi } from 'vitest';
import { logout } from '../../src/lib/auth';
import { clearSession, setSession } from '../../src/lib/stores/session.svelte';
import type { WsHandlers, WsHandle } from '../../src/lib/ws';
import {
  CLOSE_FORBIDDEN,
  CLOSE_TOO_MANY,
  CLOSE_UNAUTHORIZED,
  MAX_SESSIONS,
  TERMINAL_PATH,
  cdCommand,
  clampFontSize,
  createTerminalStore,
  parseFontSize,
  type StoreDeps,
  type TermView,
} from '../../src/lib/terminals';

function fakeView(): TermView & { disposed: boolean } {
  const view = {
    host: document.createElement('div'),
    cols: 80,
    rows: 24,
    disposed: false,
    write: vi.fn(),
    clear: vi.fn(),
    fit: vi.fn(),
    focus: vi.fn(),
    setFontSize: vi.fn(),
    onData: vi.fn(),
    onResize: vi.fn(),
    onKey: vi.fn(),
    dispose: () => {
      view.disposed = true;
    },
  };
  return view;
}

function fakeDeps() {
  const sockets: { path: string; handlers: WsHandlers; handle: WsHandle; sent: unknown[] }[] = [];
  const deps: StoreDeps = {
    createView: () => fakeView(),
    connect: (path, handlers) => {
      const sent: unknown[] = [];
      const handle: WsHandle = { send: (data) => sent.push(data), close: vi.fn() };
      sockets.push({ path, handlers, handle, sent });
      return handle;
    },
    notify: vi.fn(),
    onUnauthorized: vi.fn(),
    loadFontSize: () => 14,
    saveFontSize: vi.fn(),
  };
  return { deps, sockets };
}

describe('cdCommand', () => {
  it('quotes plain paths', () => {
    expect(cdCommand('/srv/work/data')).toBe("cd '/srv/work/data'\r");
  });

  it('escapes single quotes', () => {
    expect(cdCommand("/tmp/it's here")).toBe("cd '/tmp/it'\\''s here'\r");
  });
});

describe('font size helpers', () => {
  it('clamps and parses the saved size', () => {
    expect(clampFontSize(1)).toBe(10);
    expect(clampFontSize(99)).toBe(24);
    expect(parseFontSize(null)).toBe(14);
    expect(parseFontSize('abc')).toBe(14);
    expect(parseFontSize('18')).toBe(18);
  });
});

describe('terminal store', () => {
  it('adds a shell, connects to the terminal socket and sends cwd after open', () => {
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);

    const session = store.add("/data/o'neil");

    expect(session?.title).toBe('shell 1');
    expect(sockets[0].path).toBe(`${TERMINAL_PATH}?cols=80&rows=24`);
    sockets[0].handlers.onOpen?.();
    expect(sockets[0].sent).toEqual([
      { type: 'input', data: "cd '/data/o'\\''neil'\r" },
      { type: 'resize', cols: 80, rows: 24 },
    ]);
    expect(store.snapshot().activeId).toBe(1);
  });

  it('closes a shell, disposes its view and moves the active tab', () => {
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);
    store.add();
    store.add();

    store.close(2);

    const snapshot = store.snapshot();
    expect(snapshot.sessions.map((s) => s.id)).toEqual([1]);
    expect(snapshot.activeId).toBe(1);
    expect(sockets[1].handle.close).toHaveBeenCalled();
  });

  it('refuses a ninth shell', () => {
    const { deps } = fakeDeps();
    const store = createTerminalStore(deps);
    for (let i = 0; i < MAX_SESSIONS; i++) expect(store.add()).not.toBeNull();

    expect(store.add()).toBeNull();
    expect(store.snapshot().sessions).toHaveLength(MAX_SESSIONS);
  });

  it('marks the session ended on exit and restarts it on a new socket', () => {
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);
    const session = store.add();
    sockets[0].handlers.onMessage?.({ type: 'exit', code: 3 });
    expect(store.snapshot().sessions[0].status).toEqual({ kind: 'ended', code: 3 });

    store.restart(session!.id);

    expect(sockets).toHaveLength(2);
    expect(store.snapshot().sessions[0].status).toEqual({ kind: 'live' });
  });

  it('ignores close events from a replaced socket', () => {
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);
    const session = store.add();
    sockets[0].handlers.onMessage?.({ type: 'exit', code: 0 });
    store.restart(session!.id);

    sockets[0].handlers.onClose?.({ code: 1000 } as CloseEvent);

    expect(store.snapshot().sessions[0].status).toEqual({ kind: 'live' });
  });

  it('handles close codes for login, forbidden and too many shells', () => {
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);
    store.add();
    sockets[0].handlers.onClose?.({ code: CLOSE_FORBIDDEN } as CloseEvent);
    expect(store.snapshot().sessions[0].status).toEqual({ kind: 'forbidden' });

    store.add();
    sockets[1].handlers.onClose?.({ code: CLOSE_TOO_MANY } as CloseEvent);
    expect(deps.notify).toHaveBeenCalledWith(expect.stringContaining('Too many'), 'warn');
    expect(store.snapshot().sessions.map((s) => s.id)).toEqual([1]);

    store.add();
    sockets[2].handlers.onClose?.({ code: CLOSE_UNAUTHORIZED } as CloseEvent);
    expect(deps.onUnauthorized).toHaveBeenCalled();
  });

  it('renames with trimmed text and ignores blank names', () => {
    const { deps } = fakeDeps();
    const store = createTerminalStore(deps);
    const session = store.add();

    store.rename(session!.id, '   ');
    expect(store.snapshot().sessions[0].title).toBe('shell 1');

    store.rename(session!.id, '  build  ');
    expect(store.snapshot().sessions[0].title).toBe('build');
  });

  it('clamps font size, saves it and applies it to every view', () => {
    const { deps } = fakeDeps();
    const store = createTerminalStore(deps);
    store.add();

    store.setFontSize(40);

    expect(deps.saveFontSize).toHaveBeenCalledWith(24);
    expect(store.snapshot().fontSize).toBe(24);
    expect(store.snapshot().sessions[0].view.setFontSize).toHaveBeenCalledWith(24);
  });

  it('notifies subscribers and stops after unsubscribe', () => {
    const { deps } = fakeDeps();
    const store = createTerminalStore(deps);
    const listener = vi.fn();
    const unsubscribe = store.subscribe(listener);

    store.add();
    unsubscribe();
    store.add();

    expect(listener).toHaveBeenCalledTimes(1);
  });
});

describe('session end', () => {
  it('closes every terminal and its socket when the session is cleared', () => {
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);
    store.add();
    store.add();

    clearSession();

    expect(store.snapshot().sessions).toEqual([]);
    expect(store.snapshot().activeId).toBeNull();
    sockets.forEach(({ handle }) => expect(handle.close).toHaveBeenCalled());
  });

  it('logout empties the terminal store and closes its sockets', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('{}', { status: 200 })),
    );
    setSession({
      user: { name: 'alice', uid: 1000, home: '/home/alice', is_admin: false },
      csrf: 'token',
      config: {},
    } as never);
    const { deps, sockets } = fakeDeps();
    const store = createTerminalStore(deps);
    store.add();
    store.add();

    await logout();

    expect(store.snapshot().sessions).toEqual([]);
    sockets.forEach(({ handle }) => expect(handle.close).toHaveBeenCalled());
    vi.unstubAllGlobals();
  });
});
