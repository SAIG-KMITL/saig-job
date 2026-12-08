import File from '~icons/material-symbols/draft-outline';
  import FileCode from '~icons/material-symbols/code-blocks-outline';
  import FileImage from '~icons/material-symbols/image-outline';
  import FileText from '~icons/material-symbols/description-outline';
  import Folder from '~icons/material-symbols/folder-outline';
  import Link from '~icons/material-symbols/link';
  import Notebook from '~icons/material-symbols/book-2-outline';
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
