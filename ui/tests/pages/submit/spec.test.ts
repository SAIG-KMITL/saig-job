import { describe, expect, it } from 'vitest';
import {
  emptyForm,
  folderName,
  formToSpec,
  formatLongDuration,
  formatTimeout,
  isNotebookPath,
  parseSpecYaml,
  parseTimeout,
  prefillFromQuery,
  serverDefaultHints,
  shellQuote,
  sliderMax,
  type SubmitLimits,
  specFromJobRow,
  specToCommand,
  specToForm,
  specToYaml,
  splitNotebookPath,
  submitBody,
} from '../../../src/pages/submit/spec';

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

describe('long durations', () => {
  it('writes hours and minutes for the time limit slider', () => {
    expect(formatLongDuration(9000)).toBe('2 h 30 min');
    expect(formatLongDuration(900)).toBe('15 min');
    expect(formatLongDuration(3600)).toBe('1 h');
    expect(formatLongDuration(0)).toBe('0 min');
  });
});

describe('paths', () => {
  it('takes the folder name for the name placeholder', () => {
    expect(folderName('/srv/u/proj/')).toBe('proj');
    expect(folderName('/')).toBe('');
  });

  it('switches a typed .ipynb path to notebook mode', () => {
    expect(isNotebookPath('train.ipynb')).toBe(true);
    expect(isNotebookPath('nb/train.ipynb ')).toBe(true);
    expect(isNotebookPath('jupyter nbconvert train.ipynb')).toBe(false);
  });
});

describe('form to spec', () => {
  it('builds a command spec and drops empty optional fields', () => {
    const form = { ...emptyForm('/srv/u'), command: ' python train.py ', vram: '4' };
    expect(formToSpec(form)).toEqual({ command: 'python train.py', vram: 4 });
  });

  it('omits cpus, memory and time limit while their checkboxes are off', () => {
    const spec = formToSpec({ ...emptyForm('/srv/u'), command: 'python a.py', cpus: null, mem: null, timeoutS: null });
    expect(spec).toEqual({ command: 'python a.py', vram: 4 });
    expect(spec).not.toHaveProperty('cpus');
    expect(spec).not.toHaveProperty('mem');
    expect(spec).not.toHaveProperty('timeout');
  });

  it('sends a time limit in the daemon duration form', () => {
    const form = { ...emptyForm('/srv/u'), command: 'python a.py', timeoutS: 9000 };
    expect(formToSpec(form).timeout).toBe('150m');
  });

  it('builds a notebook spec with every field', () => {
    const form = {
      ...emptyForm('/srv/u'),
      kind: 'notebook' as const,
      notebook: 'nb/train.ipynb',
      name: 'train',
      vram: '12',
      cpus: 2,
      mem: 6,
      timeoutS: 5400,
      env: 'WANDB_MODE=offline\n# note\n',
      mounts: 'datasets:/data:ro\n',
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
    expect(form.timeoutS).toBe(5400);
    expect(form.env).toBe('A=1');
    expect(form.mounts).toBe('datasets:/data:ro');
    expect(formToSpec(form)).toEqual(spec);
  });

  it('detects notebook specs', () => {
    expect(specToForm({ notebook: 'a.ipynb', vram: 2 }, '/h').kind).toBe('notebook');
  });

  it('leaves optional limits empty when the spec has none', () => {
    const form = specToForm({ command: 'python a.py', vram: 4 }, '/h');
    expect(form.cpus).toBeNull();
    expect(form.mem).toBeNull();
    expect(form.timeoutS).toBeNull();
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

  it('reads a job file path from the query', () => {
    expect(prefillFromQuery(new URLSearchParams('job=/srv/u/proj/job.yaml&workdir=/srv/u/proj'))).toEqual({
      workdir: '/srv/u/proj',
      command: undefined,
      notebook: undefined,
      job: '/srv/u/proj/job.yaml',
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

const LIMITS_REPLY: SubmitLimits = {
  limits: { max_running: 2, max_queued: 20, max_vram_gb: 31, max_timeout_s: 86400 },
  used: { queued: 0, running: 0 },
  defaults: { cpus: 1, mem_gb: 8, timeout_s: 14400 },
  host: { cpus: 12, mem_gb: 62.7 },
};

describe('slider max', () => {
  it('uses the host CPU and RAM from the reply', () => {
    expect(sliderMax(LIMITS_REPLY)).toEqual({ cpus: 12, memGb: 62.7 });
  });

  it('falls back to the old numbers when host is unknown', () => {
    const limits = { ...LIMITS_REPLY, host: { cpus: null, mem_gb: null } };
    expect(sliderMax(limits)).toEqual({ cpus: 16, memGb: 64 });
  });

  it('falls back to the old numbers when limits are not loaded', () => {
    expect(sliderMax(null)).toEqual({ cpus: 16, memGb: 64 });
  });
});

describe('server default hints', () => {
  it('shows the server default values', () => {
    expect(serverDefaultHints(LIMITS_REPLY)).toEqual({ cpus: '1 CPU', mem: '8 GB', time: '4 h' });
  });

  it('pluralises CPUs and formats hours with minutes', () => {
    const limits = { ...LIMITS_REPLY, defaults: { cpus: 2, mem_gb: 16, timeout_s: 5400 } };
    expect(serverDefaultHints(limits)).toEqual({ cpus: '2 CPUs', mem: '16 GB', time: '1 h 30 min' });
  });
});
