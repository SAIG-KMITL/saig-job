export interface RouteMeta {
  auth?: boolean;
  full?: boolean;
  narrow?: boolean;
  admin?: boolean;
  guest?: boolean;
  shell?: boolean;
  title: string;
}

export interface RouteDef<C> {
  path: string;
  meta: RouteMeta;
  component?: C;
  load?: () => Promise<C>;
}

export interface RouteContext {
  loggedIn: boolean;
  isAdmin: boolean;
}

export type Resolved<C> =
  | { kind: 'match'; route: RouteDef<C>; params: Record<string, string>; path: string; query: URLSearchParams }
  | { kind: 'redirect'; to: string };

export interface ParsedHash {
  path: string;
  query: URLSearchParams;
}

const HOME = '/';
const LOGIN = '/login';

export function parseHash(hash: string): ParsedHash {
  const raw = hash.replace(/^#/, '') || HOME;
  const [pathPart, queryPart = ''] = raw.split('?');
  const path = pathPart.startsWith('/') ? pathPart : `/${pathPart}`;
  return { path: path.replace(/\/+$/, '') || HOME, query: new URLSearchParams(queryPart) };
}

function splitSegments(path: string): string[] {
  return path.split('/').filter((segment) => segment !== '');
}

export function matchPath(pattern: string, path: string): Record<string, string> | null {
  const wanted = splitSegments(pattern);
  const actual = splitSegments(path);
  const params: Record<string, string> = {};
  for (let i = 0; i < wanted.length; i++) {
    const seg = wanted[i];
    if (seg.startsWith('*')) {
      params[seg.slice(1)] = actual.slice(i).map(decodeURIComponent).join('/');
      return params;
    }
    if (i >= actual.length) return null;
    if (seg.startsWith(':')) params[seg.slice(1)] = decodeURIComponent(actual[i]);
    else if (seg !== actual[i]) return null;
  }
  return actual.length === wanted.length ? params : null;
}

export function loginRedirect(path: string): string {
  return `${LOGIN}?next=${encodeURIComponent(path)}`;
}

export function findRoute<C>(
  routes: RouteDef<C>[],
  path: string,
): { route: RouteDef<C>; params: Record<string, string> } | null {
  for (const route of routes) {
    const params = matchPath(route.path, path);
    if (params) return { route, params };
  }
  return null;
}

export function guardRedirect(meta: RouteMeta, path: string, ctx: RouteContext): string | null {
  if (meta.auth && !ctx.loggedIn) return loginRedirect(path);
  if (meta.admin && !ctx.isAdmin) return HOME;
  if (meta.guest && ctx.loggedIn) return HOME;
  return null;
}

export function resolve<C>(routes: RouteDef<C>[], hash: string, ctx: RouteContext): Resolved<C> {
  const { path, query } = parseHash(hash);
  const found = findRoute(routes, path);
  if (!found) return { kind: 'redirect', to: HOME };
  const to = guardRedirect(found.route.meta, path, ctx);
  if (to) return { kind: 'redirect', to };
  return { kind: 'match', route: found.route, params: found.params, path, query };
}
