import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analyticsChannelLabel, analyticsMemberLabel } from './analyticsLabels.js';
import { setLocale, loadLocale } from '../i18n/i18n.js';

setLocale('tr');

const CH = '1494456065117523980';
const USER = '1456679446496022673';

test('kanal: channelMap adıyla "# <ad>" (ham <#id> yok)', () => {
  const label = analyticsChannelLabel({ channel_id: CH, total: 42 }, { [CH]: 'sohbet' });
  assert.equal(label, '# sohbet');
  assert.ok(!label.includes('<#'));
  assert.ok(!label.includes(CH));
});

test('kanal: girdideki channel_name snapshot\'ı haritadan önce gelir', () => {
  assert.equal(
    analyticsChannelLabel({ channel_id: CH, channel_name: 'duyuru' }, { [CH]: 'sohbet' }),
    '# duyuru'
  );
});

test('kanal: sayısal id de haritada string anahtarla çözülür', () => {
  assert.equal(analyticsChannelLabel({ channel_id: 42 }, { 42: 'genel' }), '# genel');
});

test('kanal: bilinen silinmiş kanal sakin "Silinmiş kanal (<ad>)" etiketi alır', () => {
  assert.equal(
    analyticsChannelLabel({ channel_id: CH, channel_name: 'sohbet', channel_deleted: 1 }, {}),
    'Silinmiş kanal (sohbet)'
  );
  assert.equal(
    analyticsChannelLabel({ channel_id: CH, deleted: true }, { [CH]: 'sohbet' }),
    'Silinmiş kanal (sohbet)'
  );
});

test('kanal: adı bilinmeyen/silinmiş kanal -> Bilinmeyen Kanal + kısa id, tam id yok', () => {
  const label = analyticsChannelLabel({ channel_id: CH, total: 7 }, {});
  assert.equal(label, 'Bilinmeyen Kanal (#3980)');
  assert.ok(!label.includes('<#'));
  assert.ok(!label.includes(CH));
  // İki farklı bilinmeyen kanal aynı etikete çökmez (son4 ayrıştırır).
  assert.notEqual(label, analyticsChannelLabel({ channel_id: '9990001112223981' }, null));
  assert.equal(analyticsChannelLabel({}, {}), 'Bilinmeyen Kanal');
  assert.equal(analyticsChannelLabel(null, null), 'Bilinmeyen Kanal');
});

test('üye: /discord-members şekli ({id, username}) ile "@<username>"', () => {
  const label = analyticsMemberLabel({ user_id: USER, total: 9 }, [
    { id: USER, username: 'ayse', avatar: 'abc' },
  ]);
  assert.equal(label, '@ayse');
  assert.ok(!label.includes('<@'));
  assert.ok(!label.includes(USER));
});

test('üye: normalize edilmiş {id, name} ve {members:[...]} sarmalayıcısı da çözülür', () => {
  assert.equal(analyticsMemberLabel(USER, [{ id: USER, name: 'can' }]), '@can');
  assert.equal(
    analyticsMemberLabel({ user_id: USER }, { members: [{ id: USER, username: 'zeynep' }] }),
    '@zeynep'
  );
  assert.equal(
    analyticsMemberLabel({ user_id: USER, username: 'direkt' }, []),
    '@direkt'
  );
});

test('üye: listede olmayan üye -> "@kullanıcı-<ilk4>" fallback\'i, ham <@id> yok', () => {
  const label = analyticsMemberLabel({ user_id: USER }, [{ id: '111', username: 'baska' }]);
  assert.equal(label, '@kullanıcı-1456');
  assert.ok(!label.includes('<@'));
  assert.ok(!label.includes(USER));
  assert.equal(analyticsMemberLabel({ user_id: USER }, undefined), '@kullanıcı-1456');
  assert.equal(analyticsMemberLabel({ user_id: USER }, []), '@kullanıcı-1456');
});

test('üye: adı id\'ye düşen kayıt gerçek ad sanılmaz; idsiz girdi Bilinmeyen Kullanıcı', () => {
  // normalizeMembers adsız kayıtta name=id üretir — "@<tam id>" olmamalı.
  assert.equal(analyticsMemberLabel({ user_id: USER }, [{ id: USER }]), '@kullanıcı-1456');
  assert.equal(analyticsMemberLabel({}, []), 'Bilinmeyen Kullanıcı');
  assert.equal(analyticsMemberLabel(null, null), 'Bilinmeyen Kullanıcı');
});

test('en locale: etiketler panel dilini izler', async () => {
  setLocale('en');
  await loadLocale('en');
  assert.equal(analyticsChannelLabel({ channel_id: CH }, { [CH]: 'chat' }), '# chat');
  assert.equal(analyticsChannelLabel({ channel_id: CH, channel_deleted: true, channel_name: 'chat' }, {}), 'Deleted channel (chat)');
  assert.equal(analyticsChannelLabel({ channel_id: CH }, {}), 'Unknown channel (#3980)');
  assert.equal(analyticsMemberLabel({ user_id: USER }, []), '@user-1456');
  assert.equal(analyticsMemberLabel({ user_id: USER }, [{ id: USER, username: 'ayse' }]), '@ayse');
  setLocale('tr');
});
