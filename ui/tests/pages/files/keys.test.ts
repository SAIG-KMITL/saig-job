import { describe, expect, it } from 'vitest';
import { actionForKey } from '../../../src/pages/files/keys';

const none = { ctrl: false, shift: false };

describe('actionForKey', () => {
  it('maps list keys', () => {
    expect(actionForKey({ key: 'Enter', ...none })).toBe('open');
    expect(actionForKey({ key: 'Backspace', ...none })).toBe('up');
    expect(actionForKey({ key: 'Delete', ...none })).toBe('delete');
    expect(actionForKey({ key: 'F2', ...none })).toBe('rename');
    expect(actionForKey({ key: 'Escape', ...none })).toBe('clear');
  });

  it('maps arrows, with shift extending the selection', () => {
    expect(actionForKey({ key: 'ArrowDown', ...none })).toBe('next');
    expect(actionForKey({ key: 'ArrowUp', shift: true, ctrl: false })).toBe('extendPrev');
    expect(actionForKey({ key: 'ArrowRight', shift: true, ctrl: false })).toBe('extendNext');
  });

  it('maps ctrl shortcuts case-insensitively and ignores unknown keys', () => {
    expect(actionForKey({ key: 'c', ctrl: true, shift: false })).toBe('copy');
    expect(actionForKey({ key: 'V', ctrl: true, shift: false })).toBe('paste');
    expect(actionForKey({ key: 's', ctrl: true, shift: false })).toBe('save');
    expect(actionForKey({ key: 'q', ctrl: true, shift: false })).toBeNull();
    expect(actionForKey({ key: 'q', ...none })).toBeNull();
  });
});
