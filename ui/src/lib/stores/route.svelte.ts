import { resolve, type Resolved, type RouteDef } from '../router';
import type { PageComponent } from '../types';
import { session } from './session.svelte';

export const route = $state<{ current: Resolved<PageComponent> | null }>({ current: null });

let routeTable: RouteDef<PageComponent>[] = [];

export function currentContext(): { loggedIn: boolean; isAdmin: boolean } {
  return { loggedIn: session.me !== null, isAdmin: session.me?.user.is_admin ?? false };
}

export function navigate(path: string, replace = false): void {
  const hash = `#${path}`;
  if (replace) window.location.replace(`${window.location.pathname}${window.location.search}${hash}`);
  else window.location.hash = path;
}

export function resolveCurrent(): void {
  const result = resolve(routeTable, window.location.hash, currentContext());
  if (result.kind === 'redirect') {
    navigate(result.to, true);
    return;
  }
  route.current = result;
  document.title = `${result.route.meta.title} · saig-job`;
}

export function startRouter(routes: RouteDef<PageComponent>[]): () => void {
  routeTable = routes;
  const onChange = (): void => resolveCurrent();
  window.addEventListener('hashchange', onChange);
  resolveCurrent();
  return () => window.removeEventListener('hashchange', onChange);
}
