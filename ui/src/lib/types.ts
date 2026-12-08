import type { Component } from 'svelte';
import type { Icon as LucideIcon } from 'lucide-svelte';

export interface SessionUser {
  name: string;
  uid: number;
  home: string;
  is_admin: boolean;
}

export interface Me {
  user: SessionUser;
  csrf: string;
}

export interface JobSummary {
  id: number;
  owner: string;
  name: string;
  status: JobStatus;
  vram: number;
  exit_code: number | null;
  started_at: number | null;
  finished_at: number | null;
}

export type JobStatus = 'queued' | 'running' | 'done' | 'failed' | 'cancelled' | 'killed' | 'timeout';

export interface GpuReply {
  card_gb: number;
  reserve_gb: number;
  jobs_gb: number;
  free_gb: number;
  running: number;
  queued: number;
}

export type ToastKind = 'info' | 'ok' | 'warn' | 'danger';

export type IconComponent = typeof LucideIcon;

export interface Column<R> {
  key: string;
  label: string;
  sortable?: boolean;
  align?: 'left' | 'right';
  value?: (row: R) => string | number;
}

export interface SelectOption {
  value: string;
  label: string;
}

export interface Tab {
  id: string;
  label: string;
}

export interface Crumb {
  label: string;
  href?: string;
}

export interface MenuItem {
  label: string;
  icon?: IconComponent;
  hint?: string;
  danger?: boolean;
  onselect: () => void;
}

export interface PageProps {
  params: Record<string, string>;
  query: URLSearchParams;
}

export type PageComponent = Component<PageProps>;

export type FileEntryType = 'file' | 'dir' | 'link';

export interface FileEntry {
  name: string;
  type: FileEntryType;
  size: number;
  mtime: number;
  mode: string;
}

export interface FileListReply {
  path: string;
  entries: FileEntry[];
}
