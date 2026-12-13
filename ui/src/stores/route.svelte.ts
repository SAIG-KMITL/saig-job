import { resolve, type Resolved, type RouteDef } from '$lib/app/router';
import type { PageComponent } from '$lib/api/types';
import { session } from './session.svelte';

const APP_TITLE = 'SAIG Job';

// ============================
// Types
// ============================

interface RouteState {
  current: Resolved<PageComponent> | null;
  component: PageComponent | null;
  failed: boolean;
}

// ============================
// State
// ============================

export const route = $state<RouteState>({ current: null, component: null, failed: false });

let routeTable: RouteDef<PageComponent>[] = [];
let generation = 0;
const loaded = new Map<RouteDef<PageComponent>, PageComponent>();

// ============================
// Helpers
// ============================

export function currentContext(): { loggedIn: boolean; isAdmin: boolean } {
  return { loggedIn: session.me !== null, isAdmin: session.me?.user.is_admin ?? false };
}

export function navigate(path: string, replace = false): void {
  const hash = `#${path}`;
  if (replace) window.location.replace(`${window.location.pathname}${window.location.search}${hash}`);
  else window.location.hash = path;
}

async function loadComponent(def: RouteDef<PageComponent>): Promise<PageComponent> {
  if (def.component) return def.component;
  const cached = loaded.get(def);
  if (cached) return cached;
  if (!def.load) throw new Error(`route ${def.path} has no component`);
  const component = await def.load();
  loaded.set(def, component);
  return component;
}

async function showComponent(def: RouteDef<PageComponent>): Promise<void> {
  const id = ++generation;
  const ready = def.component ?? loaded.get(def) ?? null;
  route.component = ready;
  route.failed = false;
  if (ready) return;
  try {
    const component = await loadComponent(def);
    if (id === generation) route.component = component;
  } catch {
    if (id === generation) route.failed = true;
  }
}

// ============================
// Main logic
// ============================

export function resolveCurrent(): void {
  const result = resolve(routeTable, window.location.hash, currentContext());
  if (result.kind === 'redirect') {
    navigate(result.to, true);
    return;
  }
  route.current = result;
  document.title = `${result.route.meta.title} - ${APP_TITLE}`;
  void showComponent(result.route);
}

export function startRouter(routes: RouteDef<PageComponent>[]): () => void {
  routeTable = routes;
  const onChange = (): void => resolveCurrent();
  window.addEventListener('hashchange', onChange);
  resolveCurrent();
  return () => window.removeEventListener('hashchange', onChange);
}
