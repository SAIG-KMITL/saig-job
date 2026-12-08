import { File, FileCode, FileImage, FileText, Folder, Link, Notebook } from 'lucide-svelte';
import type { FileEntry } from '$lib/filesApi';
import type { IconComponent } from '$lib/types';
import { extName } from './paths';

// ============================
// Config
// ============================
const IMAGE_EXTS = ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.svg'];
const CODE_EXTS = ['.py', '.yaml', '.yml', '.json', '.sh', '.js', '.ts', '.toml'];
const TEXT_EXTS = ['.md', '.markdown', '.txt', '.log', '.csv'];

// ============================
// Main logic
// ============================
export function iconFor(entry: FileEntry): IconComponent {
  if (entry.type === 'dir') return Folder;
  if (entry.type === 'link') return Link;
  const ext = extName(entry.name);
  if (ext === '.ipynb') return Notebook;
  if (IMAGE_EXTS.includes(ext)) return FileImage;
  if (CODE_EXTS.includes(ext)) return FileCode;
  if (TEXT_EXTS.includes(ext)) return FileText;
  return File;
}
