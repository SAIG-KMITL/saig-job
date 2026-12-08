import type { RouteDef } from './router';
import type { PageComponent } from './types';
import Login from '../pages/Login.svelte';
import Dashboard from '../pages/Dashboard.svelte';
import Jobs from '../pages/Jobs.svelte';
import JobDetail from '../pages/JobDetail.svelte';
import Submit from '../pages/Submit.svelte';
import Files from '../pages/Files.svelte';
import Terminal from '../pages/Terminal.svelte';
import Guide from '../pages/Guide.svelte';
import Admin from '../pages/Admin.svelte';

export const ROUTES: RouteDef<PageComponent>[] = [
  { path: '/login', component: Login, meta: { title: 'Sign in', guest: true } },
  { path: '/', component: Dashboard, meta: { title: 'Dashboard', auth: true, shell: true } },
  { path: '/jobs', component: Jobs, meta: { title: 'Jobs', auth: true, shell: true } },
  { path: '/jobs/:id', component: JobDetail, meta: { title: 'Job', auth: true, shell: true } },
  { path: '/submit', component: Submit, meta: { title: 'New job', auth: true, shell: true } },
  { path: '/files', component: Files, meta: { title: 'Files', auth: true, shell: true, full: true } },
  { path: '/files/*path', component: Files, meta: { title: 'Files', auth: true, shell: true, full: true } },
  { path: '/terminal', component: Terminal, meta: { title: 'Terminal', auth: true, shell: true, full: true } },
  { path: '/guide', component: Guide, meta: { title: 'Guide', auth: true, shell: true } },
  { path: '/guide/:slug', component: Guide, meta: { title: 'Guide', auth: true, shell: true } },
  { path: '/admin', component: Admin, meta: { title: 'Admin', auth: true, admin: true, shell: true } },
];
