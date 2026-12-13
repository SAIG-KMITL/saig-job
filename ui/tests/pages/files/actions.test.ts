import { describe, expect, it } from 'vitest';
import { submitHref, terminalHref } from '../../../src/pages/files/actions';

describe('action links', () => {
  it('runs python files as a command in their folder', () => {
    expect(submitHref('/home/a/run.py', '.py', '/home/a')).toBe(
      '/submit?command=python%20%2Fhome%2Fa%2Frun.py&workdir=%2Fhome%2Fa',
    );
  });

  it('runs shell scripts as a bash command in their folder', () => {
    expect(submitHref('/home/a/train.sh', '.sh', '/home/a')).toBe(
      '/submit?command=bash%20%2Fhome%2Fa%2Ftrain.sh&workdir=%2Fhome%2Fa',
    );
    expect(submitHref('/home/a/x.bash', '.bash', '/home/a')).toBe(
      '/submit?command=bash%20%2Fhome%2Fa%2Fx.bash&workdir=%2Fhome%2Fa',
    );
  });

  it('runs notebooks by path and offers nothing for other files', () => {
    expect(submitHref('/home/a/n.ipynb', '.ipynb', '/home/a')).toBe(
      '/submit?notebook=%2Fhome%2Fa%2Fn.ipynb&workdir=%2Fhome%2Fa',
    );
    expect(submitHref('/home/a/x.txt', '.txt', '/home/a')).toBeNull();
  });

  it('creates a job from a yaml file', () => {
    expect(submitHref('/home/a/sweep.yaml', '.yaml', '/home/a')).toBe(
      '/submit?job=%2Fhome%2Fa%2Fsweep.yaml&workdir=%2Fhome%2Fa',
    );
    expect(submitHref('/home/a/job.yml', '.yml', '/home/a')).toBe(
      '/submit?job=%2Fhome%2Fa%2Fjob.yml&workdir=%2Fhome%2Fa',
    );
  });

  it('opens the terminal in a folder', () => {
    expect(terminalHref('/srv/saig-jobs/x')).toBe('/terminal?cwd=%2Fsrv%2Fsaig-jobs%2Fx');
  });
});
