import { navigate } from '$lib/stores/route.svelte';
import { ui } from '$lib/stores/ui.svelte';

export const CHORD_TIMEOUT_MS = 1000;
const CHORD_PREFIX = 'g';

export const CHORDS: Record<string, string> = {
  d: '/',
  j: '/jobs',
  n: '/submit',
  f: '/files',
  t: '/terminal',
  g: '/guide',
};

export const SHORTCUT_HELP: { keys: string[]; text: string }[] = [
  { keys: ['Ctrl', 'K'], text: 'Search or run' },
  { keys: ['g', 'd'], text: 'Dashboard' },
  { keys: ['g', 'j'], text: 'Jobs' },
  { keys: ['g', 'n'], text: 'New job' },
  { keys: ['g', 'f'], text: 'Files' },
  { keys: ['g', 't'], text: 'Terminal' },
  { keys: ['g', 'g'], text: 'Guide' },
  { keys: ['?'], text: 'Show shortcuts' },
  { keys: ['Esc'], text: 'Close overlay' },
];

export function pageForChord(key: string): string | null {
  return CHORDS[key] ?? null;
}

export function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName);
}

export function installShortcuts(): () => void {
  let chordArmed = false;
  let chordTimer: ReturnType<typeof setTimeout> | undefined;

  const disarm = (): void => {
    chordArmed = false;
    clearTimeout(chordTimer);
  };

  const onKey = (event: KeyboardEvent): void => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      ui.paletteOpen = !ui.paletteOpen;
      return;
    }
    if (isEditableTarget(event.target) || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === '?') ui.shortcutsOpen = true;
    else if (chordArmed) {
      const page = pageForChord(event.key);
      disarm();
      if (page) navigate(page);
    } else if (event.key === CHORD_PREFIX) {
      chordArmed = true;
      chordTimer = setTimeout(disarm, CHORD_TIMEOUT_MS);
    }
  };

  window.addEventListener('keydown', onKey);
  return () => {
    disarm();
    window.removeEventListener('keydown', onKey);
  };
}
