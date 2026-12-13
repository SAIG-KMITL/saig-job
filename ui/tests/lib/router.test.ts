import { describe, expect, it } from 'vitest';
import { guardRedirect, matchPath, parseHash, resolve, type RouteDef } from '../../src/lib/router';

const ROUTES: RouteDef<string>[] = [
  { path: '/login', component: 'login', meta: { title: 'Sign in', guest: true } },
  { path: '/', component: 'dash', meta: { title: 'Dashboard', auth: true } },
  { path: '/jobs/:id', component: 'job', meta: { title: 'Job', auth: true } },
  { path: '/files/*path', component: 'files', meta: { title: 'Files', auth: true } },
  { path: '/admin', component: 'admin', meta: { title: 'Admin', auth: true, admin: true } },
];

const USER = { loggedIn: true, isAdmin: false };
const ADMIN = { loggedIn: true, isAdmin: true };
const GUEST = { loggedIn: false, isAdmin: false };

describe('matchPath', () => {
  it('reads named params and decodes them', () => {
    expect(matchPath('/jobs/:id', '/jobs/12')).toEqual({ id: '12' });
    expect(matchPath('/jobs/:id', '/jobs/a%20b')).toEqual({ id: 'a b' });
  });

  it('collects the rest of the path for wildcards', () => {
    expect(matchPath('/files/*path', '/files/home/me/x.txt')).toEqual({ path: 'home/me/x.txt' });
    expect(matchPath('/files/*path', '/files')).toEqual({ path: '' });
  });

  it('rejects paths with different length or literals', () => {
    expect(matchPath('/jobs/:id', '/jobs')).toBeNull();
    expect(matchPath('/jobs/:id', '/jobs/1/extra')).toBeNull();
    expect(matchPath('/admin', '/adminx')).toBeNull();
  });
});

describe('parseHash', () => {
  it('splits path and query and defaults to root', () => {
    const parsed = parseHash('#/login?next=%2Fjobs');
    expect(parsed.path).toBe('/login');
    expect(parsed.query.get('next')).toBe('/jobs');
    expect(parseHash('').path).toBe('/');
    expect(parseHash('#/jobs/').path).toBe('/jobs');
  });
});

describe('guards', () => {
  it('sends guests from auth routes to login with next', () => {
    expect(guardRedirect({ title: 'x', auth: true }, '/jobs/3', GUEST)).toBe('/login?next=%2Fjobs%2F3');
  });

  it('sends non-admins from admin routes to home', () => {
    expect(guardRedirect({ title: 'x', admin: true }, '/admin', USER)).toBe('/');
    expect(guardRedirect({ title: 'x', admin: true }, '/admin', ADMIN)).toBeNull();
  });

  it('sends logged-in users away from guest routes', () => {
    expect(guardRedirect({ title: 'x', guest: true }, '/login', USER)).toBe('/');
    expect(guardRedirect({ title: 'x', guest: true }, '/login', GUEST)).toBeNull();
  });
});

describe('resolve', () => {
  it('matches a route with params and query', () => {
    const result = resolve(ROUTES, '#/jobs/7?tab=logs', USER);
    expect(result.kind).toBe('match');
    if (result.kind !== 'match') return;
    expect(result.route.component).toBe('job');
    expect(result.params).toEqual({ id: '7' });
    expect(result.query.get('tab')).toBe('logs');
  });

  it('redirects guests to login and keeps the target', () => {
    expect(resolve(ROUTES, '#/files/home', GUEST)).toEqual({ kind: 'redirect', to: '/login?next=%2Ffiles%2Fhome' });
  });

  it('redirects unknown paths to home', () => {
    expect(resolve(ROUTES, '#/nope', USER)).toEqual({ kind: 'redirect', to: '/' });
  });
});
