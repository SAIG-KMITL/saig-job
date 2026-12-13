import { describe, expect, it } from 'vitest';
import { formatEnvText, formatMountText, parseEnvText, parseMountText } from '../../src/lib/envText';

describe('env text', () => {
  it('reads one KEY=value per line and ignores comments and blank lines', () => {
    const text = '# training\n\nWANDB_MODE=offline\n  LR = 0.1 \n';
    expect(parseEnvText(text)).toEqual({ env: { WANDB_MODE: 'offline', LR: '0.1' }, errors: [] });
  });

  it('keeps everything after the first equals sign as the value', () => {
    expect(parseEnvText('URL=http://h/a?b=c').env).toEqual({ URL: 'http://h/a?b=c' });
  });

  it('reports invalid lines with their line number and skips them', () => {
    const result = parseEnvText('OK=1\nno equals here\n1BAD=2\n');
    expect(result.env).toEqual({ OK: '1' });
    expect(result.errors.map((error) => error.line)).toEqual([2, 3]);
    expect(result.errors[0].message).toBe('expected KEY=value');
  });

  it('round-trips a spec env dict', () => {
    const env = { WANDB_MODE: 'offline', A_1: 'x y', EMPTY: '' };
    expect(parseEnvText(formatEnvText(env))).toEqual({ env, errors: [] });
  });

  it('formats nothing for an empty dict', () => {
    expect(formatEnvText({})).toBe('');
  });
});

describe('mount text', () => {
  it('reads one mount per line with an optional ro or rw mode', () => {
    const text = 'datasets:/data:ro\nout:/work\n# note\n';
    expect(parseMountText(text)).toEqual({ mounts: ['datasets:/data:ro', 'out:/work'], errors: [] });
  });

  it('reports lines that are not name:/path with an optional mode', () => {
    const result = parseMountText('datasets\nout:/work:rr\nok:/x:rw');
    expect(result.mounts).toEqual(['ok:/x:rw']);
    expect(result.errors.map((error) => error.line)).toEqual([1, 2]);
    expect(result.errors[1].message).toBe('"rr" is not ro or rw');
  });

  it('round-trips a spec mounts list', () => {
    const mounts = ['datasets:/data:ro', 'out:/work'];
    expect(parseMountText(formatMountText(mounts))).toEqual({ mounts, errors: [] });
  });
});
