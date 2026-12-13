import type { RouteDef } from './router';
import type { PageComponent } from '$lib/api/types';
import Login from '$lib/pages/login/Login.svelte';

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
    load: lazy(() => import('$lib/pages/dashboard/Dashboard.svelte')),
    meta: { title: 'Dashboard', auth: true, shell: true },
  },
  { path: '/jobs', load: lazy(() => import('$lib/pages/jobs/Jobs.svelte')), meta: { title: 'Jobs', auth: true, shell: true } },
  {
    path: '/jobs/:id',
    load: lazy(() => import('$lib/pages/jobs/JobDetail.svelte')),
    meta: { title: '', auth: true, shell: true },
  },
  {
    path: '/submit',
    load: lazy(() => import('$lib/pages/submit/Submit.svelte')),
    meta: { title: 'New job', auth: true, shell: true, narrow: true },
  },
  {
    path: '/files',
    load: lazy(() => import('$lib/pages/files/Files.svelte')),
    meta: { title: 'Files', auth: true, shell: true, full: true },
  },
  {
    path: '/files/*path',
    load: lazy(() => import('$lib/pages/files/Files.svelte')),
    meta: { title: 'Files', auth: true, shell: true, full: true },
  },
  {
    path: '/terminal',
    load: lazy(() => import('$lib/pages/terminal/Terminal.svelte')),
    meta: { title: 'Terminal', auth: true, shell: true, full: true },
  },
  {
    path: '/guide',
    load: lazy(() => import('$lib/pages/guide/Guide.svelte')),
    meta: { title: 'Guide', auth: true, shell: true },
  },
  {
    path: '/guide/:slug',
    load: lazy(() => import('$lib/pages/guide/Guide.svelte')),
    meta: { title: 'Guide', auth: true, shell: true },
  },
  {
    path: '/admin',
    load: lazy(() => import('$lib/pages/admin/Admin.svelte')),
    meta: { title: 'Admin', auth: true, admin: true, shell: true },
  },
];
