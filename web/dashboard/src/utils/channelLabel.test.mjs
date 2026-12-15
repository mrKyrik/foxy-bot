import { test } from 'node:test';
import assert from 'node:assert/strict';
import { resolveChannelName, channelDisplayLabel } from './channelLabel.js';
import { setLocale, loadLocale } from '../i18n/i18n.js';

setLocale('tr');

test('bilinen silinmis kanal: "Silinmis kanal (<ad>)"', () => {
  assert.equal(
    channelDisplayLabel({ id: '42', name: 'sohbet', deleted: true }),
    'Silinmiş kanal (sohbet)'
  );
  assert.equal(
    channelDisplayLabel({ id: '42', name: 'sohbet', channel_deleted: 1 }, { hashPrefix: true }),
    'Silinmiş kanal (sohbet)'
  );
});

test('aktif kanal adi oldugu gibi (mesaj sayfasinda # on eki)', () => {
  assert.equal(channelDisplayLabel({ id: '42', name: 'sohbet' }), 'sohbet');
  assert.equal(channelDisplayLabel({ id: '42', name: 'sohbet' }, { hashPrefix: true }), '# sohbet');
});

test('adi hicbir yerde yoksa Bilinmeyen Kanal', () => {
  assert.equal(channelDisplayLabel({ id: '42', name: '42', deleted: true }), 'Bilinmeyen Kanal');
  assert.equal(channelDisplayLabel({ id: 'Bilinmeyen Kanal', name: 'Bilinmeyen Kanal' }), 'Bilinmeyen Kanal');
  assert.equal(channelDisplayLabel({}), 'Bilinmeyen Kanal');
});

test('resolveChannelName: JOIN adi > details snapshot > null', () => {
  assert.equal(resolveChannelName({ channel_name: 'a', details_obj: { channel_name: 'b' } }), 'a');
  assert.equal(resolveChannelName({ channel_name: null, details_obj: { channel_name: 'b' } }), 'b');
  assert.equal(resolveChannelName({}), null);
  assert.equal(resolveChannelName(null), null);
});

test('en locale: unknown/deleted channel labels follow panel locale', async () => {
  setLocale('en');
  await loadLocale('en');
  assert.equal(channelDisplayLabel({}), 'Unknown channel');
  assert.equal(channelDisplayLabel({ id: '42', name: 'chat', deleted: true }), 'Deleted channel (chat)');
  setLocale('tr');
});
