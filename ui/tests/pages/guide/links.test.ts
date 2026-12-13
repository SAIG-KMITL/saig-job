import { describe, expect, it } from 'vitest';
import { rewriteDocLink } from '../../../src/pages/guide/links';

describe('rewriteDocLink', () => {
  it('maps doc links to guide routes', () => {
    expect(rewriteDocLink('foo.md')).toBe('#/guide/foo');
    expect(rewriteDocLink('foo.md#x')).toBe('#/guide/foo');
    expect(rewriteDocLink('./setup-guide.md')).toBe('#/guide/setup-guide');
  });

  it('leaves other links unchanged', () => {
    expect(rewriteDocLink('https://example.com/a.md')).toBe('https://example.com/a.md');
    expect(rewriteDocLink('#section')).toBe('#section');
    expect(rewriteDocLink('notes.txt')).toBe('notes.txt');
  });
});
