import { ApiError, api } from './api';
import { clearSession, setSession } from './stores/session.svelte';
import type { Me } from './types';

const DEFAULT_NEXT = '/';

export function safeNext(value: string | null): string {
  if (!value || !value.startsWith('/') || value.startsWith('//')) return DEFAULT_NEXT;
  return value;
}

export async function loadSession(): Promise<void> {
  try {
    setSession(await api<Me>('GET', '/auth/me'));
  } catch {
    clearSession();
  }
}

export async function login(username: string, password: string): Promise<Me> {
  const me = await api<Me>('POST', '/auth/login', { username, password });
  setSession(me);
  return me;
}

export async function logout(): Promise<void> {
  try {
    await api<object>('POST', '/auth/logout');
  } finally {
    clearSession();
  }
}

export const BAD_CREDENTIALS = 'Wrong username or password.';

export function loginErrorText(err: unknown): string {
  if (!(err instanceof ApiError)) return 'Could not reach the server.';
  if (err.status === 429) return `Too many tries, wait ${err.retryAfter ?? 0} s.`;
  if (err.status === 401) return BAD_CREDENTIALS;
  return err.message;
}
