import { describe, expect, it } from 'vitest';
import { toYaml } from '../../src/lib/yaml';

describe('toYaml', () => {
  it('writes nested maps and lists with two-space indent', () => {
    const text = toYaml({ name: 'train', env: { SEED: '1' }, mounts: [{ path: '/data', mode: 'ro' }] });
    expect(text).toBe('name: train\nenv:\n  SEED: "1"\nmounts:\n  - path: /data\n    mode: ro\n');
  });
});
