import { describe, expect, it, vi, type Mock } from 'vitest';
import {
  createHttpTransport,
  nextChunkEnd,
  progressRatio,
  speedBps,
  UploadQueue,
  UploadError,
  type UploadTransport,
} from '../../src/lib/uploads';

const CHUNK = 8;

function blobOf(size: number): Blob {
  return new Blob([new Uint8Array(size)]);
}

function source(path: string, size: number) {
  return { path, size, data: blobOf(size) };
}

interface FakeTransport {
  init: Mock<(path: string, size: number) => Promise<string>>;
  put: Mock<(id: string, offset: number, chunk: Blob, signal: AbortSignal) => Promise<number>>;
  done: Mock<(id: string) => Promise<void>>;
  cancel: Mock<(id: string) => Promise<void>>;
}

function fakeTransport(overrides: Partial<UploadTransport> = {}): FakeTransport {
  const base = {
    init: vi.fn(async (path: string) => `id-${path}`),
    put: vi.fn(async (_id: string, offset: number, chunk: Blob) => offset + chunk.size),
    done: vi.fn(async () => undefined),
    cancel: vi.fn(async () => undefined),
  };
  return { ...base, ...overrides } as unknown as FakeTransport;
}

function queueOf(transport: UploadTransport): UploadQueue {
  return new UploadQueue(transport, { concurrency: 3, chunkBytes: () => CHUNK });
}

describe('chunk math', () => {
  it('caps each chunk at the chunk size and the file end', () => {
    expect(nextChunkEnd(0, 20, CHUNK)).toBe(8);
    expect(nextChunkEnd(16, 20, CHUNK)).toBe(20);
  });

  it('computes speed and progress', () => {
    expect(speedBps(0, 1000, 2048, 2000)).toBe(2048);
    expect(speedBps(0, 1000, 10, 1000)).toBe(0);
    expect(progressRatio({ id: 1, path: '/a', size: 0, sent: 0, status: 'done', error: null, uploadId: null })).toBe(1);
  });
});

describe('UploadQueue', () => {
  it('sends a file in chunks at increasing offsets and then finishes it', async () => {
    const transport = fakeTransport();
    const queue = queueOf(transport);
    const [id] = queue.add([source('/home/a/f.bin', 20)]);
    await queue.idle();

    const offsets = transport.put.mock.calls.map((call) => [call[1], call[2].size]);
    expect(offsets).toEqual([
      [0, 8],
      [8, 8],
      [16, 4],
    ]);
    expect(transport.done).toHaveBeenCalledWith('id-/home/a/f.bin');
    expect(queue.snapshot().find((item) => item.id === id)).toMatchObject({ status: 'done', sent: 20 });
  });

  it('finishes an empty file without sending chunks', async () => {
    const transport = fakeTransport();
    const queue = queueOf(transport);
    queue.add([source('/home/a/empty', 0)]);
    await queue.idle();
    expect(transport.put).not.toHaveBeenCalled();
    expect(transport.done).toHaveBeenCalledTimes(1);
    expect(queue.snapshot()[0].status).toBe('done');
  });

  it('retry resumes from the last acknowledged offset without a new init', async () => {
    let failOnce = true;
    const transport = fakeTransport({
      put: vi.fn(async (_id: string, offset: number, chunk: Blob) => {
        if (offset === 8 && failOnce) {
          failOnce = false;
          throw new UploadError(500, 'disk hiccup');
        }
        return offset + chunk.size;
      }),
    });
    const queue = queueOf(transport);
    const [id] = queue.add([source('/home/a/f.bin', 20)]);
    await queue.idle();
    expect(queue.snapshot()[0]).toMatchObject({ status: 'error', sent: 8, error: 'disk hiccup' });

    queue.retry(id);
    await queue.idle();
    expect(transport.init).toHaveBeenCalledTimes(1);
    const offsets = transport.put.mock.calls.map((call) => call[1]);
    expect(offsets).toEqual([0, 8, 8, 16]);
    expect(queue.snapshot()[0].status).toBe('done');
  });

  it('restarts the upload when the server forgot the session (404)', async () => {
    let gone = true;
    const transport = fakeTransport({
      put: vi.fn(async (_id: string, offset: number, chunk: Blob) => {
        if (offset === 8 && gone) {
          gone = false;
          throw new UploadError(404, 'no such upload');
        }
        return offset + chunk.size;
      }),
    });
    const queue = queueOf(transport);
    const [id] = queue.add([source('/home/a/f.bin', 16)]);
    await queue.idle();
    queue.retry(id);
    await queue.idle();
    expect(transport.init).toHaveBeenCalledTimes(2);
    expect(queue.snapshot()[0].status).toBe('done');
  });

  it('keeps at most three files in flight', async () => {
    let inFlight = 0;
    let peak = 0;
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => (release = resolve));
    const transport = fakeTransport({
      init: vi.fn(async (path: string) => {
        inFlight++;
        peak = Math.max(peak, inFlight);
        await gate;
        return `id-${path}`;
      }),
      done: vi.fn(async () => {
        inFlight--;
      }),
    });
    const queue = queueOf(transport);
    queue.add([1, 2, 3, 4, 5].map((n) => source(`/f${n}`, 4)));
    await vi.waitFor(() => expect(inFlight).toBe(3));
    expect(queue.snapshot().filter((item) => item.status === 'queued')).toHaveLength(2);

    release();
    await queue.idle();
    expect(peak).toBe(3);
    expect(queue.snapshot().every((item) => item.status === 'done')).toBe(true);
  });

  it('cancelling a queued file never starts it', async () => {
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => (release = resolve));
    const transport = fakeTransport({
      init: vi.fn(async (path: string) => {
        await gate;
        return `id-${path}`;
      }),
    });
    const queue = new UploadQueue(transport, { concurrency: 1, chunkBytes: () => CHUNK });
    queue.add([source('/a', 4)]);
    const [waitingId] = queue.add([source('/b', 4)]);
    queue.cancel(waitingId);
    release();
    await queue.idle();
    expect(transport.init).toHaveBeenCalledTimes(1);
    expect(queue.snapshot().find((item) => item.id === waitingId)?.status).toBe('cancelled');
  });

  it('cancelling an active file stops further chunks', async () => {
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => (release = resolve));
    const transport = fakeTransport({
      put: vi.fn(async (_id: string, offset: number, chunk: Blob, signal: AbortSignal) => {
        if (offset === 0) await gate;
        if (signal.aborted) throw new DOMException('aborted', 'AbortError');
        return offset + chunk.size;
      }),
    });
    const queue = queueOf(transport);
    const [id] = queue.add([source('/big', 24)]);
    await vi.waitFor(() => expect(transport.put).toHaveBeenCalledTimes(1));
    queue.cancel(id);
    release();
    await queue.idle();
    expect(transport.put).toHaveBeenCalledTimes(1);
    expect(transport.done).not.toHaveBeenCalled();
    expect(queue.snapshot()[0].status).toBe('cancelled');
  });

  it('cancelling a started upload tells the server to drop it', async () => {
    const transport = fakeTransport({ put: vi.fn(() => new Promise<number>(() => undefined)) });
    const queue = queueOf(transport);
    const [id] = queue.add([source('/big', 24)]);
    await vi.waitFor(() => expect(transport.put).toHaveBeenCalledTimes(1));
    queue.cancel(id);
    expect(transport.cancel).toHaveBeenCalledWith('id-/big');
  });

  it('notifies subscribers on change', async () => {
    const queue = queueOf(fakeTransport());
    const listener = vi.fn();
    const stop = queue.subscribe(listener);
    queue.add([source('/x', 4)]);
    await queue.idle();
    stop();
    expect(listener).toHaveBeenCalled();
  });
});

describe('createHttpTransport', () => {
  it('sends the chunk to the upload URL with the offset and CSRF header', async () => {
    const fetchFn = vi.fn(async () => new Response(JSON.stringify({ received: 12 }), { status: 200 }));
    const transport = createHttpTransport(fetchFn as unknown as typeof fetch, () => 'tok');
    const received = await transport.put('abc', 8, blobOf(4), new AbortController().signal);

    expect(received).toBe(12);
    const [url, init] = fetchFn.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe('/api/files/upload/abc?offset=8');
    expect(init.method).toBe('PUT');
    expect((init.headers as Record<string, string>)['X-CSRF-Token']).toBe('tok');
  });

  it('turns an error reply into an UploadError with the server message', async () => {
    const fetchFn = vi.fn(
      async () => new Response(JSON.stringify({ error: { code: 'conflict', message: 'busy' } }), { status: 409 }),
    );
    const transport = createHttpTransport(fetchFn as unknown as typeof fetch, () => 'tok');
    await expect(transport.done('abc')).rejects.toMatchObject({ status: 409, message: 'busy' });
  });
});
