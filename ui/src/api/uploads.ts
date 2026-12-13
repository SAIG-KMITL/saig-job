// ============================
// Config
// ============================
export const UPLOAD_CONCURRENCY = 3;
const UPLOAD_PREFIX = '/api/files/upload';
const CSRF_HEADER = 'X-CSRF-Token';
const GONE_STATUS = 404;

// ============================
// Types
// ============================
export type UploadStatus = 'queued' | 'uploading' | 'done' | 'error' | 'cancelled';

export interface UploadSource {
  path: string;
  size: number;
  data: Blob;
}

export interface UploadItem {
  id: number;
  path: string;
  size: number;
  sent: number;
  status: UploadStatus;
  error: string | null;
  uploadId: string | null;
}

export interface UploadTransport {
  init(path: string, size: number): Promise<string>;
  put(uploadId: string, offset: number, chunk: Blob, signal: AbortSignal): Promise<number>;
  done(uploadId: string): Promise<void>;
  cancel(uploadId: string): Promise<void>;
}

export interface UploadOptions {
  concurrency: number;
  chunkBytes: () => number;
}

export class UploadError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'UploadError';
    this.status = status;
  }
}

type Listener = () => void;

// ============================
// Helpers
// ============================
export function speedBps(prevSent: number, prevAt: number, sent: number, at: number): number {
  if (at <= prevAt) return 0;
  return (sent - prevSent) / ((at - prevAt) / 1000);
}

export function progressRatio(item: UploadItem): number {
  if (item.size === 0) return item.status === 'done' ? 1 : 0;
  return Math.min(1, item.sent / item.size);
}

export function nextChunkEnd(offset: number, size: number, chunkBytes: number): number {
  return Math.min(offset + chunkBytes, size);
}

async function failIfNotOk(res: Response): Promise<unknown> {
  const body = await res.json().catch(() => null);
  if (res.ok) return body ?? {};
  const message = body?.error?.message ?? res.statusText;
  throw new UploadError(res.status, message);
}

export function createHttpTransport(fetchFn: typeof fetch, csrf: () => string): UploadTransport {
  const jsonHeaders = (): Record<string, string> => ({ 'Content-Type': 'application/json', [CSRF_HEADER]: csrf() });

  return {
    async init(path, size) {
      const res = await fetchFn(`${UPLOAD_PREFIX}/init`, {
        method: 'POST',
        credentials: 'same-origin',
        headers: jsonHeaders(),
        body: JSON.stringify({ path, size }),
      });
      const body = (await failIfNotOk(res)) as { upload_id: string };
      return body.upload_id;
    },
    async put(uploadId, offset, chunk, signal) {
      const res = await fetchFn(`${UPLOAD_PREFIX}/${encodeURIComponent(uploadId)}?offset=${offset}`, {
        method: 'PUT',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/octet-stream', [CSRF_HEADER]: csrf() },
        body: chunk,
        signal,
      });
      const body = (await failIfNotOk(res)) as { received: number };
      return body.received;
    },
    async done(uploadId) {
      const res = await fetchFn(`${UPLOAD_PREFIX}/${encodeURIComponent(uploadId)}/done`, {
        method: 'POST',
        credentials: 'same-origin',
        headers: jsonHeaders(),
      });
      await failIfNotOk(res);
    },
    async cancel(uploadId) {
      const res = await fetchFn(`${UPLOAD_PREFIX}/${encodeURIComponent(uploadId)}`, {
        method: 'DELETE',
        credentials: 'same-origin',
        headers: { [CSRF_HEADER]: csrf() },
      });
      await failIfNotOk(res);
    },
  };
}

// ============================
// Upload queue
// ============================
export class UploadQueue {
  private readonly transport: UploadTransport;
  private readonly options: UploadOptions;
  private items: UploadItem[] = [];
  private sources = new Map<number, UploadSource>();
  private controllers = new Map<number, AbortController>();
  private listeners = new Set<Listener>();
  private idleWaiters: Array<() => void> = [];
  private nextId = 1;

  constructor(transport: UploadTransport, options: UploadOptions) {
    this.transport = transport;
    this.options = options;
  }

  snapshot(): UploadItem[] {
    return this.items.map((item) => ({ ...item }));
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  add(sources: UploadSource[]): number[] {
    const ids = sources.map((source) => {
      const id = this.nextId++;
      this.sources.set(id, source);
      this.items.push({
        id,
        path: source.path,
        size: source.size,
        sent: 0,
        status: 'queued',
        error: null,
        uploadId: null,
      });
      return id;
    });
    this.pump();
    return ids;
  }

  cancel(id: number): void {
    const item = this.find(id);
    if (!item || (item.status !== 'queued' && item.status !== 'uploading')) return;
    item.status = 'cancelled';
    this.controllers.get(id)?.abort();
    if (item.uploadId !== null) void this.transport.cancel(item.uploadId).catch(() => undefined);
    this.notify();
    this.pump();
  }

  retry(id: number): void {
    const item = this.find(id);
    if (!item || item.status !== 'error') return;
    item.status = 'queued';
    item.error = null;
    this.notify();
    this.pump();
  }

  clearFinished(): void {
    this.items = this.items.filter(
      (item) => item.status === 'queued' || item.status === 'uploading' || item.status === 'error',
    );
    this.notify();
  }

  idle(): Promise<void> {
    if (!this.busy()) return Promise.resolve();
    return new Promise((resolve) => this.idleWaiters.push(resolve));
  }

  private find(id: number): UploadItem | undefined {
    return this.items.find((item) => item.id === id);
  }

  private busy(): boolean {
    return this.items.some((item) => item.status === 'queued' || item.status === 'uploading');
  }

  private notify(): void {
    this.listeners.forEach((listener) => listener());
  }

  private pump(): void {
    const uploading = this.items.filter((item) => item.status === 'uploading').length;
    let slots = this.options.concurrency - uploading;
    for (const item of this.items) {
      if (slots <= 0) break;
      if (item.status !== 'queued') continue;
      item.status = 'uploading';
      slots--;
      void this.run(item);
    }
    this.notify();
  }

  private async run(item: UploadItem): Promise<void> {
    const source = this.sources.get(item.id);
    if (!source) return;
    const controller = new AbortController();
    this.controllers.set(item.id, controller);
    try {
      await this.transfer(item, source, controller.signal);
      if (item.status === 'uploading') {
        item.status = 'done';
        item.sent = source.size;
      }
    } catch (err) {
      if (item.status === 'uploading') this.fail(item, err);
    } finally {
      this.controllers.delete(item.id);
      this.pump();
      if (!this.busy()) this.releaseIdle();
    }
  }

  private async transfer(item: UploadItem, source: UploadSource, signal: AbortSignal): Promise<void> {
    if (item.uploadId === null) item.uploadId = await this.transport.init(source.path, source.size);
    while (item.sent < source.size) {
      if (item.status !== 'uploading') return;
      const end = nextChunkEnd(item.sent, source.size, this.options.chunkBytes());
      const received = await this.transport.put(item.uploadId, item.sent, source.data.slice(item.sent, end), signal);
      if (received <= item.sent) throw new UploadError(0, `upload stalled at byte ${item.sent}`);
      item.sent = Math.min(received, source.size);
      this.notify();
    }
    if (item.status !== 'uploading') return;
    await this.transport.done(item.uploadId);
  }

  private fail(item: UploadItem, err: unknown): void {
    if (err instanceof UploadError && err.status === GONE_STATUS) {
      item.uploadId = null;
      item.sent = 0;
    }
    item.status = 'error';
    item.error = err instanceof Error ? err.message : String(err);
    this.notify();
  }

  private releaseIdle(): void {
    this.idleWaiters.splice(0).forEach((resolve) => resolve());
  }
}
