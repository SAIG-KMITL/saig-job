import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { openWs, RECONNECT_DELAYS_MS } from '../../src/lib/ws';

class FakeSocket {
  static instances: FakeSocket[] = [];
  binaryType = '';
  onopen: (() => void) | null = null;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;

  constructor(readonly url: string) {
    FakeSocket.instances.push(this);
  }

  send(): void {}

  close(): void {}

  drop(): void {
    this.onclose?.({} as CloseEvent);
  }
}

function latest(): FakeSocket {
  return FakeSocket.instances[FakeSocket.instances.length - 1];
}

beforeEach(() => {
  vi.useFakeTimers();
  FakeSocket.instances = [];
  vi.stubGlobal('WebSocket', FakeSocket);
});

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe('openWs reconnect', () => {
  it('re-reads the path function on each reconnect', () => {
    let offset = 0;
    openWs(() => `/ws/logs/7?offset=${offset}`, { reconnect: true });
    expect(latest().url).toMatch(/offset=0$/);
    offset = 42;
    latest().drop();
    vi.advanceTimersByTime(RECONNECT_DELAYS_MS[0]);
    expect(latest().url).toMatch(/offset=42$/);
  });

  it('waits 1, 2, then 5 seconds between attempts', () => {
    openWs('/ws/logs/7', { reconnect: true });
    for (const delay of RECONNECT_DELAYS_MS) {
      const before = FakeSocket.instances.length;
      latest().drop();
      vi.advanceTimersByTime(delay - 1);
      expect(FakeSocket.instances.length).toBe(before);
      vi.advanceTimersByTime(1);
      expect(FakeSocket.instances.length).toBe(before + 1);
    }
  });

  it('does not reconnect after close()', () => {
    const handle = openWs('/ws/logs/7', { reconnect: true });
    handle.close();
    latest().drop();
    vi.advanceTimersByTime(RECONNECT_DELAYS_MS[0]);
    expect(FakeSocket.instances.length).toBe(1);
  });
});
