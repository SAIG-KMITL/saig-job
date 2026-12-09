import { shellQuote } from './paths';

// ============================
// Config
// ============================
const PYTHON_EXT = '.py';
const NOTEBOOK_EXT = '.ipynb';
const SHELL_EXTS = ['.sh', '.bash'];
const YAML_EXTS = ['.yaml', '.yml'];

// ============================
// Main logic
// ============================
export function submitHref(path: string, ext: string, workdir: string): string | null {
  const dir = encodeURIComponent(workdir);
  if (ext === PYTHON_EXT) {
    const command = encodeURIComponent(`python ${shellQuote(path)}`);
    return `/submit?command=${command}&workdir=${dir}`;
  }
  if (SHELL_EXTS.includes(ext)) {
    const command = encodeURIComponent(`bash ${shellQuote(path)}`);
    return `/submit?command=${command}&workdir=${dir}`;
  }
  if (ext === NOTEBOOK_EXT) return `/submit?notebook=${encodeURIComponent(path)}&workdir=${dir}`;
  if (YAML_EXTS.includes(ext)) return `/submit?job=${encodeURIComponent(path)}&workdir=${dir}`;
  return null;
}

export function terminalHref(dir: string): string {
  return `/terminal?cwd=${encodeURIComponent(dir)}`;
}
