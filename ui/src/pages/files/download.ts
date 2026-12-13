import { downloadUrl } from '$lib/api/files';

// ============================
// Main logic
// ============================
export function triggerDownload(path: string, name: string): void {
  const link = document.createElement('a');
  link.href = downloadUrl(path);
  link.download = name;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
}
