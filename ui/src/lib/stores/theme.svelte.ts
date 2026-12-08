export type Theme = 'dark' | 'light';

const THEME_KEY = 'saig.theme';
const DARK_QUERY = '(prefers-color-scheme: dark)';

export const theme = $state<{ value: Theme }>({ value: 'light' });

export function systemTheme(): Theme {
  return window.matchMedia(DARK_QUERY).matches ? 'dark' : 'light';
}

export function applyTheme(value: Theme): void {
  document.documentElement.dataset.theme = value;
}

export function setTheme(value: Theme): void {
  theme.value = value;
  localStorage.setItem(THEME_KEY, value);
  applyTheme(value);
}

export function toggleTheme(): void {
  setTheme(theme.value === 'dark' ? 'light' : 'dark');
}

export function initTheme(): void {
  const saved = localStorage.getItem(THEME_KEY) as Theme | null;
  theme.value = saved ?? systemTheme();
  applyTheme(theme.value);
}
