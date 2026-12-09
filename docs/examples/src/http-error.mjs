import {SafeFetchError} from '@agustinpobletec/safe-fetch-guard';

const clientInputErrors = new Set([
  'INVALID_URL', 'CREDENTIALS', 'SCHEME', 'PORT', 'HOST', 'ADDRESS',
]);

export function publicFailure(error) {
  if (!(error instanceof SafeFetchError)) {
    return {status: 502, code: 'FETCH_FAILED'};
  }
  if (error.code === 'TIMEOUT') return {status: 504, code: error.code};
  return {
    status: clientInputErrors.has(error.code) ? 400 : 502,
    code: error.code,
  };
}
