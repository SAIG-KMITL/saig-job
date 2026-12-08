// ============================
// Config
// ============================

const SECONDS_PER_MINUTE = 60;
const SECONDS_PER_HOUR = 3600;
const MS_PER_SECOND = 1000;
const EMPTY_VALUE = '—';

// ============================
// Main logic
// ============================

export function formatDuration(totalSeconds: number): string {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(seconds / SECONDS_PER_HOUR);
  const minutes = Math.floor((seconds % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE);
  const rest = seconds % SECONDS_PER_MINUTE;
  if (hours > 0) return `${hours}h ${pad(minutes)}m`;
  if (minutes > 0) return `${minutes}m ${pad(rest)}s`;
  return `${rest}s`;
}

function pad(value: number): string {
  return String(value).padStart(2, '0');
}

export function formatTime(unixSeconds: number | null): string {
  if (unixSeconds === null) return EMPTY_VALUE;
  return new Date(unixSeconds * MS_PER_SECOND).toLocaleString();
}

export function formatGb(value: number | null): string {
  return value === null ? EMPTY_VALUE : value.toFixed(1);
}

export function runDurationS(started: number | null, finished: number | null, nowS: number): number | null {
  if (started === null) return null;
  return (finished ?? nowS) - started;
}

export function formatRunDuration(started: number | null, finished: number | null, nowS: number): string {
  const seconds = runDurationS(started, finished, nowS);
  return seconds === null ? EMPTY_VALUE : formatDuration(seconds);
}
