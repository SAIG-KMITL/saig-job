import { api } from '$lib/api/api';
import type { IconComponent } from '$lib/api/types';
import ScrollText from '~icons/material-symbols/article-outline';
import LogIn from '~icons/material-symbols/login';
import Upload from '~icons/material-symbols/upload';
import CirclePlus from '~icons/material-symbols/add-circle-outline';
import SquareTerminal from '~icons/material-symbols/terminal';

// ============================
// Config
// ============================

export const TOUR_SLUG = 'tour';
export const TOUR_TITLE = 'Quick tour';
const DOCS_PATH = '/docs';

// ============================
// Types
// ============================

export interface DocPage {
  slug: string;
  title: string;
}

export interface TourStep {
  title: string;
  text: string;
  icon: IconComponent;
}

export type DocContents = Record<string, string | null>;

// ============================
// Main logic
// ============================

export const TOUR_STEPS: TourStep[] = [
  { title: 'Log in', text: 'Sign in with your Linux account. Jobs and files run as that user.', icon: LogIn },
  {
    title: 'Upload files',
    text: 'Drag files or folders from your computer onto the Files page, or use Upload.',
    icon: Upload,
  },
  { title: 'New job', text: 'Write a command or pick a notebook, set VRAM and time, then Submit.', icon: CirclePlus },
  {
    title: 'Watch logs',
    text: 'Open a job to follow its live log. You can cancel it from the same page.',
    icon: ScrollText,
  },
  { title: 'Use terminal', text: 'Open a shell on the server in Terminal. It runs as you.', icon: SquareTerminal },
];

export const TOUR_PAGE: DocPage = { slug: TOUR_SLUG, title: TOUR_TITLE };

export function tourText(): string {
  return TOUR_STEPS.map((step) => `${step.title}\n${step.text}`).join('\n');
}

export async function fetchDocPages(): Promise<DocPage[]> {
  return (await api<{ pages: DocPage[] }>('GET', DOCS_PATH)).pages;
}

export async function fetchDocMarkdown(slug: string): Promise<string> {
  return (await api<{ markdown: string }>('GET', `${DOCS_PATH}/${encodeURIComponent(slug)}`)).markdown;
}
