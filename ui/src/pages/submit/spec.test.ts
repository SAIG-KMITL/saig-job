import { describe, expect, it } from 'vitest';
import {
  emptyForm,
  formToSpec,
  formatMount,
  formatTimeout,
  parseMount,
  parseSpecYaml,
  parseTimeout,
  prefillFromQuery,
  shellQuote,
  specFromJobRow,
  specToCommand,
  specToForm,
  specToYaml,
  splitNotebookPath,
  submitBody,
} from './spec';

describe('shellQuote', () => {
  it('leaves plain words alone', () => {
    expect(shellQuote('train.py')).toBe('train.py');
    expect(shellQuote('datasets:/data:ro')).toBe('datasets:/data:ro');
  });

  it('quotes spaces, empty values and single quotes', () => {
    expect(shellQuote('my run')).toBe("'my run'");
    expect(shellQuote('')).toBe("''");
    expect(shellQuote("it's")).toBe("'it'\\''s'");
  });
});

describe('timeouts', () => {
  it('formats with the largest unit that divides evenly', () => {
    expect(formatTimeout(14400)).toBe('4h');
    expect(formatTimeout(5400)).toBe('90m');
    expect(formatTimeout(90)).toBe('90s');
  });

  it('parses the daemon duration grammar', () => {
    expect(parseTimeout('30m')).toBe(1800);
    expect(parseTimeout('4h')).toBe(14400);
    expect(parseTimeout('120')).toBe(120);
    expect(parseTimeout('0m')).toBeNull();
    expect(parseTimeout('1h30m')).toBeNull();
  });
});

describe('mounts', () => {
  it('round-trips read-only and read-write mounts', () => {
    expect(parseMount('datasets:/data:ro')).toEqual({ source: 'datasets', target: '/data', mode: 'ro' });
    expect(formatMount({ source: 'datasets', target: '/data', mode: 'ro' })).toBe('datasets:/data:ro');
    expect(parseMount('out:/work')).toEqual({ source: 'out', target: '/work', mode: 'rw' });
    expect(formatMount({ source: 'out', target: '/work', mode: 'rw' })).toBe('out:/work');
  });
});

describe('form to spec', () => {
  it('builds a command spec and drops empty optional fields', () => {
    const form = { ...emptyForm('/srv/u'), command: ' python train.py ', vram: '4' };
    expect(formToSpec(form)).toEqual({ command: 'python train.py', vram: 4 });
  });

  it('builds a notebook spec with every field', () => {
    const form = {
      ...emptyForm('/srv/u'),
      kind: 'notebook' as const,
      notebook: 'nb/train.ipynb',
      name: 'train',
      vram: '12',
      cpus: '2',
      mem: '6',
      timeoutHours: '1',
      timeoutMinutes: '30',
      env: [
        { key: 'WANDB_MODE', value: 'offline' },
        { key: ' ', value: 'x' },
      ],
      mounts: [{ source: 'datasets', target: '/data', mode: 'ro' as const }],
    };
    expect(formToSpec(form)).toEqual({
      name: 'train',
      notebook: 'nb/train.ipynb',
      vram: 12,
      cpus: 2,
      mem: 6,
      timeout: '90m',
      mounts: ['datasets:/data:ro'],
      env: { WANDB_MODE: 'offline' },
    });
  });

  it('puts the working folder beside the spec, not inside it', () => {
    const form = { ...emptyForm('/srv/u/proj'), command: 'python a.py', vram: '1' };
    expect(submitBody(form)).toEqual({ spec: { command: 'python a.py', vram: 1 }, workdir: '/srv/u/proj' });
  });
});

describe('spec to form', () => {
  it('round-trips a spec through the form', () => {
    const spec = {
      name: 'train',
      command: 'python train.py',
      vram: 4,
      cpus: 1,
      mem: 6,
      timeout: '90m',
      mounts: ['datasets:/data:ro'],
      env: { A: '1' },
    };
    const form = specToForm(spec, '/srv/u');
    expect(form.timeoutHours).toBe('1');
    expect(form.timeoutMinutes).toBe('30');
    expect(formToSpec(form)).toEqual(spec);
  });

  it('detects notebook specs', () => {
    expect(specToForm({ notebook: 'a.ipynb', vram: 2 }, '/h').kind).toBe('notebook');
  });
});

describe('yaml', () => {
  it('writes and reads the same spec', () => {
    const spec = { command: 'python train.py', vram: 4, env: { A: 'x y' } };
    expect(parseSpecYaml(specToYaml(spec))).toEqual(spec);
  });

  it('rejects a document that is not a set of fields', () => {
    expect(() => parseSpecYaml('- a\n- b\n')).toThrow('set of fields');
    expect(() => parseSpecYaml('')).toThrow('set of fields');
  });
});

describe('cli command', () => {
  it('builds a run command with quoted flag values', () => {
    const spec = {
      name: 'my run',
      command: 'python train.py',
      vram: 4,
      timeout: '4h',
      mounts: ['datasets:/data:ro'],
      env: { K: 'a b' },
    };
    expect(specToCommand(spec)).toBe(
      "saig-job run --vram 4 --name 'my run' --timeout 4h --mount datasets:/data:ro --env 'K=a b' -- python train.py",
    );
  });

  it('builds the short form for a plain command', () => {
    expect(specToCommand({ command: 'python train.py', vram: 4 })).toBe('saig-job run --vram 4 -- python train.py');
  });

  it('uses submit for notebooks because run takes commands only', () => {
    expect(specToCommand({ notebook: 'train.ipynb', vram: 4 })).toBe('saig-job submit');
  });
});

describe('job row and prefill', () => {
  it('maps a job row to a spec and skips the internal notebook command', () => {
    const row = {
      name: 'train',
      notebook: 'train.ipynb',
      command: ['bash', '-c', 'script'],
      vram: 4,
      cpus: 1,
      mem_gb: 6,
      timeout_s: 14400,
      mounts: [],
      env: {},
      workdir: '/srv/u/proj',
    };
    expect(specFromJobRow(row)).toEqual({
      name: 'train',
      notebook: 'train.ipynb',
      vram: 4,
      cpus: 1,
      mem: 6,
      timeout: '4h',
      mounts: [],
      env: {},
    });
  });

  it('reads command, notebook and workdir from the query', () => {
    expect(prefillFromQuery(new URLSearchParams('command=python%20a.py&workdir=/srv/u'))).toEqual({
      workdir: '/srv/u',
      command: 'python a.py',
      notebook: undefined,
    });
  });

  it('splits an absolute notebook path into folder and file', () => {
    expect(splitNotebookPath('/srv/u/proj/train.ipynb')).toEqual({ workdir: '/srv/u/proj', notebook: 'train.ipynb' });
    expect(prefillFromQuery(new URLSearchParams('notebook=/srv/u/proj/train.ipynb'))).toEqual({
      workdir: '/srv/u/proj',
      command: undefined,
      notebook: 'train.ipynb',
    });
  });
});
