export function singleFlight<A extends unknown[]>(task: (...args: A) => Promise<void>): (...args: A) => Promise<void> {
  let inFlight = false;
  return async (...args: A) => {
    if (inFlight) return;
    inFlight = true;
    try {
      await task(...args);
    } finally {
      inFlight = false;
    }
  };
}
