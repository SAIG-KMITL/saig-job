import type { JobSummary } from '$lib/api/types';

export const RECENT_JOBS_LIMIT = 5;

export type PaletteGroup = 'Pages' | 'Jobs' | 'Actions';

export interface PaletteItem {
  id: string;
  group: PaletteGroup;
  label: string;
  hint?: string;
  path?: string;
  run?: () => void | Promise<void>;
}

export interface PaletteActions {
  toggleTheme: () => void;
  logout: () => Promise<void>;
}

export const PAGE_ITEMS: PaletteItem[] = [
  { id: 'page-/', group: 'Pages', label: 'Dashboard', path: '/' },
  { id: 'page-/jobs', group: 'Pages', label: 'Jobs', path: '/jobs', hint: 'g j' },
  { id: 'page-/submit', group: 'Pages', label: 'New job', path: '/submit', hint: 'g n' },
  { id: 'page-/files', group: 'Pages', label: 'Files', path: '/files', hint: 'g f' },
  { id: 'page-/terminal', group: 'Pages', label: 'Terminal', path: '/terminal', hint: 'g t' },
  { id: 'page-/guide', group: 'Pages', label: 'Guide', path: '/guide', hint: 'g g' },
];

export const ADMIN_PAGE_ITEM: PaletteItem = { id: 'page-/admin', group: 'Pages', label: 'Admin', path: '/admin' };

export function jobItems(jobs: JobSummary[]): PaletteItem[] {
  return jobs.slice(0, RECENT_JOBS_LIMIT).map((job) => ({
    id: `job-${job.id}`,
    group: 'Jobs',
    label: `Job #${job.id} ${job.name}`,
    hint: job.status,
    path: `/jobs/${job.id}`,
  }));
}

export function actionItems(actions: PaletteActions): PaletteItem[] {
  return [
    { id: 'act-new', group: 'Actions', label: 'New job', path: '/submit' },
    { id: 'act-upload', group: 'Actions', label: 'Upload files', path: '/files' },
    { id: 'act-terminal', group: 'Actions', label: 'Open terminal', path: '/terminal' },
    { id: 'act-theme', group: 'Actions', label: 'Toggle theme', run: actions.toggleTheme },
    { id: 'act-logout', group: 'Actions', label: 'Log out', run: actions.logout },
  ];
}

export function buildItems(jobs: JobSummary[], isAdmin: boolean, actions: PaletteActions): PaletteItem[] {
  const pages = isAdmin ? [...PAGE_ITEMS, ADMIN_PAGE_ITEM] : PAGE_ITEMS;
  return [...pages, ...jobItems(jobs), ...actionItems(actions)];
}
