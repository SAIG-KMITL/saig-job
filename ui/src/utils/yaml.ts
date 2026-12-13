import { stringify } from 'yaml';

const YAML_INDENT = 2;

export function toYaml(value: unknown): string {
  return stringify(value, { indent: YAML_INDENT, lineWidth: 0 });
}
