import { ApiError, api } from './api';
import { clearSession, setSession } from '$lib/stores/session.svelte';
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

export const BAD_CREDENTIALS = 'Wrong user name or password.';
export const EMPTY_CREDENTIALS = 'Enter your user name and password.';

export function credentialsError(username: string, password: string): string | null {
  return username.trim() && password ? null : EMPTY_CREDENTIALS;
}

export function retryText(seconds: number): string {
  const minutes = Math.floor(seconds / 60);
  return `Too many tries. Try again in ${minutes} min ${seconds % 60} s.`;
}

export function loginErrorText(err: unknown): string {
  if (!(err instanceof ApiError)) return 'Could not reach the server.';
  if (err.status === 429) return retryText(err.retryAfter ?? 0);
  if (err.status === 401) return BAD_CREDENTIALS;
  return err.message;
}
