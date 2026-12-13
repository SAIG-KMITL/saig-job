import { appConfig, csrfToken } from '$lib/stores/session.svelte';
import { createHttpTransport, speedBps, UPLOAD_CONCURRENCY, UploadQueue, type UploadItem } from '$lib/api/uploads';

// ============================
// Types
// ============================
export interface UploadRow extends UploadItem {
  speed: number;
}

interface Sample {
  sent: number;
  at: number;
}

// ============================
// State
// ============================
export const uploads = $state<{ rows: UploadRow[] }>({ rows: [] });

const samples = new Map<number, Sample>();

export const uploadQueue = new UploadQueue(
  createHttpTransport((input, init) => fetch(input, init), csrfToken),
  { concurrency: UPLOAD_CONCURRENCY, chunkBytes: () => appConfig().upload_chunk_bytes },
);

// ============================
// Helpers
// ============================
function rowsFrom(items: UploadItem[], now: number): UploadRow[] {
  return items.map((item) => {
    const prev = samples.get(item.id);
    const speed = prev && item.status === 'uploading' ? speedBps(prev.sent, prev.at, item.sent, now) : 0;
    samples.set(item.id, { sent: item.sent, at: now });
    return { ...item, speed };
  });
}

// ============================
// Entry point
// ============================
uploadQueue.subscribe(() => {
  uploads.rows = rowsFrom(uploadQueue.snapshot(), Date.now());
});
