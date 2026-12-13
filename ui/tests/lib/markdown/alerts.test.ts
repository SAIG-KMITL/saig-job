import { describe, expect, it } from 'vitest';
import { renderMarkdown } from '../../../src/lib/markdown';

function render(source: string): HTMLElement {
  const root = document.createElement('div');
  root.innerHTML = renderMarkdown(source);
  return root;
}

describe('github alerts', () => {
  it.each([
    ['NOTE', 'Note'],
    ['TIP', 'Tip'],
    ['IMPORTANT', 'Important'],
    ['WARNING', 'Warning'],
    ['CAUTION', 'Caution'],
  ])('renders the %s marker as an alert with its title', (marker, title) => {
    const root = render(`> [!${marker}]\n> Body text`);
    const alert = root.querySelector(`.alert-${marker.toLowerCase()}`);
    expect(alert?.classList.contains('alert')).toBe(true);
    expect(alert?.querySelector('.alert-title')?.textContent).toBe(title);
    expect(alert?.querySelector('.alert-title svg')).not.toBeNull();
    expect(alert?.textContent).toContain('Body text');
    expect(alert?.querySelector('blockquote')).toBeNull();
  });

  it('accepts a lowercase marker', () => {
    const root = render('> [!tip]\n> Lower case');
    expect(root.querySelector('.alert.alert-tip .alert-title')?.textContent).toBe('Tip');
    expect(root.textContent).not.toContain('[!tip]');
  });

  it('keeps a normal blockquote as a blockquote', () => {
    const root = render('> Just a quote');
    expect(root.querySelector('blockquote')?.textContent).toContain('Just a quote');
    expect(root.querySelector('.alert')).toBeNull();
  });

  it('keeps a marker that is not on the first line as plain text', () => {
    const root = render('> Intro line\n> [!NOTE]\n> Later');
    expect(root.querySelector('blockquote')).not.toBeNull();
    expect(root.querySelector('.alert')).toBeNull();
    expect(root.textContent).toContain('[!NOTE]');
  });

  it('keeps text on the marker line as plain blockquote', () => {
    const root = render('> [!NOTE] inline text');
    expect(root.querySelector('blockquote')).not.toBeNull();
    expect(root.querySelector('.alert')).toBeNull();
  });
});
