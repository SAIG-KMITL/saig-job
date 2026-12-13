import { describe, expect, it } from 'vitest';
import { languageFor, previewKindFor } from '../../../src/pages/files/languages';

describe('file kinds', () => {
  it('picks the editor language by extension', () => {
    expect(languageFor('.py')).toBe('python');
    expect(languageFor('.yml')).toBe('yaml');
    expect(languageFor('.txt')).toBe('plain');
  });

  it('picks the preview kind by extension', () => {
    expect(previewKindFor('.png')).toBe('image');
    expect(previewKindFor('.ipynb')).toBe('notebook');
    expect(previewKindFor('.md')).toBe('markdown');
    expect(previewKindFor('.py')).toBe('text');
  });
});
