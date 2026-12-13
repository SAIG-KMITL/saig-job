import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { api, ApiError } from '../../src/lib/api';
import { session, setSession } from '../../src/lib/stores/session.svelte';

const ME = {
  user: { name: 'alice', uid: 1000, home: '/home/alice', is_admin: false },
  csrf: 'tok-123',
  config: { jobs_root: '/jobs', upload_chunk_bytes: 1024, home: '/home/alice' },
};

function jsonResponse(status: number, body: unknown, headers: Record<string, string> = {}): Response {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json', ...headers },
  });
}

describe('api', () => {
  beforeEach(() => {
    setSession(ME);
    window.location.hash = '#/jobs';
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    session.me = null;
  });

  it('sends the CSRF header on non-GET requests only', async () => {
    const fetchMock = vi.fn().mockImplementation(async () => jsonResponse(200, { ok: true }));
    vi.stubGlobal('fetch', fetchMock);

    await api('POST', '/jobs/3/cancel');
    await api('GET', '/jobs');

    const [postUrl, postInit] = fetchMock.mock.calls[0];
    const [, getInit] = fetchMock.mock.calls[1];
    expect(postUrl).toBe('/api/jobs/3/cancel');
    expect(postInit.credentials).toBe('same-origin');
    expect(postInit.headers['X-CSRF-Token']).toBe('tok-123');
    expect(getInit.headers['X-CSRF-Token']).toBeUndefined();
  });

  it('sends a JSON body with a content type', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse(200, {}));
    vi.stubGlobal('fetch', fetchMock);

    await api('POST', '/jobs', { spec: { a: 1 }, workdir: '/w' });

    const init = fetchMock.mock.calls[0][1];
    expect(init.headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(init.body)).toEqual({ spec: { a: 1 }, workdir: '/w' });
  });

  it('parses the error envelope into ApiError', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(409, { error: { code: 'conflict', message: 'changed' } })),
    );

    const err = await api('PUT', '/files/write').catch((e: unknown) => e);

    expect(err).toBeInstanceOf(ApiError);
    expect(err).toMatchObject({ status: 409, code: 'conflict', message: 'changed', retryAfter: null });
  });

  it('reads Retry-After on 429 responses', async () => {
    const res = jsonResponse(429, { error: { code: 'rate_limited', message: 'slow down' } }, { 'Retry-After': '42' });
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(res));

    const err = (await api('POST', '/auth/login').catch((e: unknown) => e)) as ApiError;

    expect(err.status).toBe(429);
    expect(err.retryAfter).toBe(42);
  });

  it('clears the session and redirects to login on 401', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(401, { error: { code: 'unauthenticated', message: 'no' } })),
    );

    await expect(api('GET', '/jobs')).rejects.toMatchObject({ status: 401 });

    expect(session.me).toBeNull();
    expect(window.location.hash).toBe('#/login?next=%2Fjobs');
  });

  it('returns an empty object for empty bodies', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(null, { status: 200 })));

    await expect(api('POST', '/auth/logout')).resolves.toEqual({});
  });
});
