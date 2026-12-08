import type { Me, SessionUser } from '../types';

export const session = $state<{ me: Me | null }>({ me: null });

export function setSession(me: Me): void {
  session.me = me;
}

export function clearSession(): void {
  session.me = null;
}

export function currentUser(): SessionUser | null {
  return session.me?.user ?? null;
}

export function csrfToken(): string {
  return session.me?.csrf ?? '';
}
