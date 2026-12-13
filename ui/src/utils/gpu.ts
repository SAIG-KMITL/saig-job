import type { GpuReply } from '$lib/api/types';

// ============================
// Types
// ============================

export interface GpuUsage {
  used: number;
  total: number;
}

// ============================
// Main logic
// ============================

export function gpuUsage(reply: GpuReply): GpuUsage {
  return { used: reply.jobs_gb, total: Math.max(0, reply.card_gb - reply.reserve_gb) };
}
