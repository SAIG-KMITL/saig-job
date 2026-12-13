import { describe, expect, it } from 'vitest';
import { fieldMessages, firstErrorKey, formErrors, hasErrors, serverErrorField, visibleErrors } from '../../../src/pages/submit/validate';
import { emptyForm, type SubmitForm } from '../../../src/pages/submit/spec';

const READY: SubmitForm = { ...emptyForm('/srv/u'), command: 'python train.py' };

describe('formErrors', () => {
  it('has no errors for a ready command form', () => {
    expect(hasErrors(formErrors(READY, 31))).toBe(false);
  });

  it('asks for a command or a notebook depending on the kind', () => {
    expect(formErrors({ ...READY, command: ' ' }, 31).command).toHaveLength(1);
    const notebook = { ...READY, kind: 'notebook' as const, notebook: '' };
    expect(formErrors(notebook, 31).notebook).toHaveLength(1);
    expect(formErrors(notebook, 31).command).toEqual([]);
  });

  it('checks GPU memory against the number and the user limit', () => {
    expect(formErrors({ ...READY, vram: '' }, 31).vram).toHaveLength(1);
    expect(formErrors({ ...READY, vram: 'abc' }, 31).vram).toHaveLength(1);
    expect(formErrors({ ...READY, vram: '0' }, 31).vram).toHaveLength(1);
    expect(formErrors({ ...READY, vram: '40' }, 31).vram).toEqual(['Your limit is 31 GB']);
    expect(formErrors({ ...READY, vram: '40' }, null).vram).toEqual([]);
  });

  it('reports bad env and mount lines with their line numbers', () => {
    const form = { ...READY, env: 'OK=1\nbad line', mounts: 'x:/y\nnope' };
    expect(formErrors(form, 31).env).toEqual(['Line 2: expected KEY=value']);
    expect(formErrors(form, 31).mounts).toEqual(['Line 2: expected name:/path or name:/path:ro']);
  });
});

describe('error display', () => {
  it('shows errors only after the field was touched or on submit', () => {
    const errors = formErrors({ ...READY, command: '' }, 31);
    expect(hasErrors(visibleErrors(errors, {}, false))).toBe(false);
    expect(visibleErrors(errors, { command: true }, false).command).toHaveLength(1);
    expect(visibleErrors(errors, {}, true).command).toHaveLength(1);
  });

  it('finds the first field to focus in form order', () => {
    const errors = formErrors({ ...READY, command: '', workdir: '' }, 31);
    expect(firstErrorKey(errors)).toBe('command');
    expect(firstErrorKey(formErrors(READY, 31))).toBeNull();
  });

  it('maps server messages to the field they concern', () => {
    expect(serverErrorField('vram 40 is above your limit of 31 GB')).toBe('vram');
    expect(serverErrorField('mount datasets is not in your Files')).toBe('mounts');
    expect(serverErrorField('timeout 30h is above your limit')).toBeNull();
  });

  it('puts a server message under its field, or keeps the client message', () => {
    const shown = visibleErrors(formErrors({ ...READY, vram: '' }, 31), {}, true);
    expect(fieldMessages(shown, 'vram too big', 'vram')).toEqual({ vram: 'Enter GPU memory in GB' });
    expect(fieldMessages(visibleErrors(formErrors(READY, 31), {}, true), 'vram too big', 'vram')).toEqual({
      vram: 'vram too big',
    });
  });
});
