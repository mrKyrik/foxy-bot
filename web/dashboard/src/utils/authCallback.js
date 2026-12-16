// Auth callback + forced-logout reason classification (pure, testable).
//
// Discord redirects back with ?error=access_denied (user cancelled /
// denied) or ?error=<other> WITHOUT a code. Treating every code-less
// return as "code not found" misreports a denial. Raw params
// (error_description) and raw backend/Discord bodies must never reach
// the UI: this module only ever yields locale keys.

export const CALLBACK_TIMEOUT_MS = 15000;
export const AUTH_REASON_STORAGE_KEY = 'kumiho_auth_reason';

// params: URLSearchParams-like (has .get). Returns a locale key for the
// pre-exchange failures, or null when a code is present to exchange.
export function callbackPreExchangeErrorKey(params) {
  const discordError = params?.get?.('error');
  if (discordError) {
    return discordError === 'access_denied'
      ? 'common.callback_access_denied'
      : 'common.callback_generic_failure';
  }
  if (!params?.get?.('code')) return 'common.callback_no_code';
  return null;
}

// Map a failed exchange to a locale key WITHOUT surfacing the raw
// backend/Discord body or axios message. Only the timeout/cancel shape
// is inspected; every other failure is the generic localized message.
export function mapCallbackExchangeError(err) {
  const name = err?.name || err?.cause?.name || '';
  const code = err?.code || '';
  if (
    name === 'TimeoutError' || name === 'AbortError' ||
    code === 'ECONNABORTED' || code === 'ERR_CANCELED' ||
    /timed?\s?out|abort/i.test(String(err?.cause?.message || ''))
  ) {
    return 'common.callback_timed_out';
  }
  return 'common.callback_generic_failure';
}

// 401/403 forced-logout reason -> locale key (shown on the login page
// after the token wipe + reload, via AUTH_REASON_STORAGE_KEY).
export function authFailureReasonKey(status) {
  if (status === 401) return 'common.session_expired';
  if (status === 403) return 'common.no_permission';
  return null;
}
