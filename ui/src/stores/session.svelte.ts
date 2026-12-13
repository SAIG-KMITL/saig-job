import type { AppConfig, Me, SessionUser } from '$lib/api/types';

export const session = $state<{ me: Me | null }>({ me: null });

export function setSession(me: Me): void {
  session.me = me;
}

const clearListeners = new Set<() => void>();

export function onSessionClear(listener: () => void): () => void {
  clearListeners.add(listener);
  return () => clearListeners.delete(listener);
}

export function clearSession(): void {
  session.me = null;
  clearListeners.forEach((listener) => listener());
}

export function currentUser(): SessionUser | null {
  return session.me?.user ?? null;
}

export function appConfig(): AppConfig {
  if (session.me === null) throw new Error('not logged in');
  return session.me.config;
}

export function csrfToken(): string {
  return session.me?.csrf ?? '';
}
