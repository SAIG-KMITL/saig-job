import type { GpuReply } from './types';

export interface GpuUsage {
  used: number;
  total: number;
}

export function gpuUsage(reply: GpuReply): GpuUsage {
  return { used: Math.max(0, reply.card_gb - reply.free_gb), total: reply.card_gb };
}
