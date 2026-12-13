import { describe, expect, it } from 'vitest';
import { ApiError } from '../../src/lib/api';
import { BAD_CREDENTIALS, credentialsError, EMPTY_CREDENTIALS, loginErrorText, retryText } from '../../src/lib/auth';

describe('credentialsError', () => {
  it('blocks an empty user name or password', () => {
    expect(credentialsError('', 'pw')).toBe(EMPTY_CREDENTIALS);
    expect(credentialsError('   ', 'pw')).toBe(EMPTY_CREDENTIALS);
    expect(credentialsError('me', '')).toBe(EMPTY_CREDENTIALS);
  });

  it('allows filled fields', () => {
    expect(credentialsError('me', 'pw')).toBeNull();
  });
});

describe('loginErrorText', () => {
  it('shows minutes and seconds for a rate limit', () => {
    expect(loginErrorText(new ApiError(429, 'rate_limited', 'slow', 149))).toBe(
      'Too many tries. Try again in 2 min 29 s.',
    );
  });

  it('shows the wrong credentials text on 401', () => {
    expect(loginErrorText(new ApiError(401, 'bad', 'x'))).toBe(BAD_CREDENTIALS);
  });

  it('formats retry time under a minute', () => {
    expect(retryText(45)).toBe('Too many tries. Try again in 0 min 45 s.');
  });
});
