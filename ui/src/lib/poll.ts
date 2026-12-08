export const LIVE_POLL_MS = 5000;
export const HISTORY_POLL_MS = 60000;

export interface Poller {
  start(): void;
  stop(): void;
}

export function createPoller(task: () => Promise<void>, intervalMs: number, doc: Document = document): Poller {
  let timer: ReturnType<typeof setInterval> | undefined;
  let active = false;

  function run(): void {
    void task();
  }

  function pause(): void {
    clearInterval(timer);
    timer = undefined;
  }

  function resume(): void {
    if (timer !== undefined || doc.hidden) return;
    run();
    timer = setInterval(run, intervalMs);
  }

  function onVisibilityChange(): void {
    if (doc.hidden) pause();
    else resume();
  }

  function start(): void {
    if (active) return;
    active = true;
    doc.addEventListener('visibilitychange', onVisibilityChange);
    resume();
  }

  function stop(): void {
    active = false;
    doc.removeEventListener('visibilitychange', onVisibilityChange);
    pause();
  }

  return { start, stop };
}
