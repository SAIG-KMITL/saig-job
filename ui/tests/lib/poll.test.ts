import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createPoller } from '../../src/lib/poll';

function fakeDocument(): Document {
  return Object.assign(new EventTarget(), { hidden: false }) as unknown as Document;
}

function setHidden(doc: Document, hidden: boolean): void {
  Object.defineProperty(doc, 'hidden', { value: hidden, configurable: true });
  doc.dispatchEvent(new Event('visibilitychange'));
}

describe('createPoller', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('runs immediately and then on each interval', async () => {
    const task = vi.fn(async () => {});
    const poller = createPoller(task, 1000, fakeDocument());
    poller.start();
    expect(task).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(3000);
    expect(task).toHaveBeenCalledTimes(4);
    poller.stop();
  });

  it('pauses while the document is hidden and resumes with an immediate run', async () => {
    const doc = fakeDocument();
    const task = vi.fn(async () => {});
    const poller = createPoller(task, 1000, doc);
    poller.start();
    setHidden(doc, true);
    vi.advanceTimersByTime(5000);
    expect(task).toHaveBeenCalledTimes(1);
    setHidden(doc, false);
    expect(task).toHaveBeenCalledTimes(2);
    vi.advanceTimersByTime(1000);
    expect(task).toHaveBeenCalledTimes(3);
    poller.stop();
  });

  it('does not run while hidden until the tab is shown again', async () => {
    const doc = fakeDocument();
    Object.defineProperty(doc, 'hidden', { value: true, configurable: true });
    const task = vi.fn(async () => {});
    const poller = createPoller(task, 1000, doc);
    poller.start();
    expect(task).not.toHaveBeenCalled();
    setHidden(doc, false);
    expect(task).toHaveBeenCalledTimes(1);
    vi.advanceTimersByTime(3000);
    expect(task).toHaveBeenCalledTimes(4);
    poller.stop();
  });
});
