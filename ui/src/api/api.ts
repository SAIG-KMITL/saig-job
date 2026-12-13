import { clearSession, csrfToken } from '$lib/stores/session.svelte';

const API_PREFIX = '/api';
const CSRF_HEADER = 'X-CSRF-Token';
const LOGIN_HASH = '#/login';
const SAFE_METHOD = 'GET';

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly retryAfter: number | null;

  constructor(status: number, code: string, message: string, retryAfter: number | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.retryAfter = retryAfter;
  }
}

export function redirectToLogin(currentHash: string): void {
  if (currentHash.startsWith(LOGIN_HASH)) return;
  const next = currentHash.replace(/^#/, '') || '/';
  window.location.hash = `${LOGIN_HASH}?next=${encodeURIComponent(next)}`;
}

export function handleUnauthorized(): void {
  clearSession();
  redirectToLogin(window.location.hash);
}

export function parseRetryAfter(value: string | null): number | null {
  if (!value) return null;
  const seconds = Number(value);
  return Number.isFinite(seconds) ? seconds : null;
}

export async function parseError(res: Response): Promise<ApiError> {
  const body = await res.json().catch(() => null);
  const error = body?.error ?? {};
  const retryAfter = parseRetryAfter(res.headers.get('Retry-After'));
  return new ApiError(res.status, error.code ?? 'internal', error.message ?? res.statusText, retryAfter);
}

function buildHeaders(method: string, hasBody: boolean): Record<string, string> {
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (hasBody) headers['Content-Type'] = 'application/json';
  if (method !== SAFE_METHOD) headers[CSRF_HEADER] = csrfToken();
  return headers;
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(API_PREFIX + path, {
    method,
    credentials: 'same-origin',
    headers: buildHeaders(method, body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (res.status === 401) {
    handleUnauthorized();
    throw await parseError(res);
  }
  if (!res.ok) throw await parseError(res);
  const text = await res.text();
  return (text ? JSON.parse(text) : {}) as T;
}
