import type { RouteDef } from './router';
import type { PageComponent } from './types';
import Login from '../pages/Login.svelte';

// ============================
// Helpers
// ============================

function lazy(loader: () => Promise<{ default: PageComponent }>): () => Promise<PageComponent> {
  return () => loader().then((mod) => mod.default);
}

// ============================
// Config
// ============================

export const ROUTES: RouteDef<PageComponent>[] = [
  { path: '/login', component: Login, meta: { title: 'Sign in', guest: true } },
  {
    path: '/',
    load: lazy(() => import('../pages/Dashboard.svelte')),
    meta: { title: 'Dashboard', auth: true, shell: true },
  },
  { path: '/jobs', load: lazy(() => import('../pages/Jobs.svelte')), meta: { title: 'Jobs', auth: true, shell: true } },
  {
    path: '/jobs/:id',
    load: lazy(() => import('../pages/JobDetail.svelte')),
    meta: { title: 'Job', auth: true, shell: true },
  },
  {
    path: '/submit',
    load: lazy(() => import('../pages/Submit.svelte')),
    meta: { title: 'New job', auth: true, shell: true, narrow: true },
  },
  {
    path: '/files',
    load: lazy(() => import('../pages/Files.svelte')),
    meta: { title: 'Files', auth: true, shell: true, full: true },
  },
  {
    path: '/files/*path',
    load: lazy(() => import('../pages/Files.svelte')),
    meta: { title: 'Files', auth: true, shell: true, full: true },
  },
  {
    path: '/terminal',
    load: lazy(() => import('../pages/Terminal.svelte')),
    meta: { title: 'Terminal', auth: true, shell: true, full: true },
  },
  {
    path: '/guide',
    load: lazy(() => import('../pages/Guide.svelte')),
    meta: { title: 'Guide', auth: true, shell: true },
  },
  {
    path: '/guide/:slug',
    load: lazy(() => import('../pages/Guide.svelte')),
    meta: { title: 'Guide', auth: true, shell: true },
  },
  {
    path: '/admin',
    load: lazy(() => import('../pages/Admin.svelte')),
    meta: { title: 'Admin', auth: true, admin: true, shell: true },
  },
];
