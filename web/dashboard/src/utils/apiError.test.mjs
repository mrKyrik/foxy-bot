import { test } from 'node:test';
import assert from 'node:assert/strict';
import { getApiError, getRequestError, getGenericApiError } from './apiError.js';
import { setLocale } from '../i18n/i18n.js';

setLocale('tr');

test('string error/detail oldugu gibi doner; error oncelikli', () => {
  assert.equal(getApiError({ error: 'Bozuk istek' }), 'Bozuk istek');
  assert.equal(getApiError({ detail: 'Bulunamadı' }), 'Bulunamadı');
  assert.equal(getApiError({ error: 'E', detail: 'D' }), 'E');
});

test('non-string detail/error -> fallback (ham [object Object] yok)', () => {
  const fb = 'Jenerik mesaj';
  assert.equal(getApiError({ detail: { loc: ['x'], msg: 'bad' } }, fb), fb);
  assert.equal(getApiError({ detail: [{ msg: 'bad' }] }, fb), fb);
  assert.equal(getApiError({ error: 422 }, fb), fb);
  assert.equal(getApiError({ detail: '' }, fb), fb);
  assert.equal(getApiError({ detail: '   ' }, fb), fb);
});

test('mesaj yoksa fallback; fallback verilmezse jenerik, null ise null', () => {
  assert.equal(getApiError({}, 'FB'), 'FB');
  assert.equal(getApiError(null, 'FB'), 'FB');
  assert.equal(getApiError(undefined), getGenericApiError());
  assert.equal(getApiError({ error: 'x' }, null), 'x');
  assert.equal(getApiError({}, null), null);
  assert.equal(getApiError({ detail: { a: 1 } }, null), null);
});

test('getRequestError: yanit string mesaji, yoksa fallback (err.message ham degil)', () => {
  const axiosErr = (data) => ({ response: { data }, message: 'Request failed with status code 401' });
  assert.equal(getRequestError(axiosErr({ detail: 'Oturum süresi doldu' }), 'FB'), 'Oturum süresi doldu');
  assert.equal(getRequestError(axiosErr({ error: 'Yetkisiz' }), 'FB'), 'Yetkisiz');
  assert.equal(getRequestError(axiosErr({ detail: [{ msg: 'bad' }] }), 'FB'), 'FB');
  // Ag hatasi: response yok, ham "Network Error" sizdirilmaz
  assert.equal(getRequestError(new Error('Network Error'), 'FB'), 'FB');
  assert.equal(getRequestError(null, 'FB'), 'FB');
  assert.equal(getRequestError(undefined), getGenericApiError());
});
