import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { analyticsChannelLabel, analyticsMemberLabel } from '../utils/analyticsLabels.js';
import { setLocale } from '../i18n/i18n.js';

setLocale('tr');

const here = dirname(fileURLToPath(import.meta.url));
const overviewSource = readFileSync(join(here, 'OverviewPage.jsx'), 'utf8');

// /stats/{guild} top_channels girdisi yalniz {channel_id,total} tasir (name/last_active yok);
// Overview ayni analyticsLabels koprusunu channelMap ile kullanir, yeni cozumleyici yok.
const CH = '1494456065117523980';
const USER = '1456679446496022673';

test('overview top_channels: channelMap adiyla "# <ad>", ham <#id> yok', () => {
  const label = analyticsChannelLabel({ channel_id: CH, total: 42 }, { [CH]: 'sohbet' });
  assert.equal(label, '# sohbet');
  assert.ok(!label.includes('<#') && !label.includes(CH));
});

test('overview top_channels: bilinmeyen/silinmis kanal sakin fallback, tam id yok', () => {
  assert.equal(analyticsChannelLabel({ channel_id: CH, total: 7 }, {}), 'Bilinmeyen Kanal (#3980)');
  assert.equal(analyticsChannelLabel({ channel_id: CH, total: 7 }, undefined), 'Bilinmeyen Kanal (#3980)');
  assert.equal(
    analyticsChannelLabel({ channel_id: CH, total: 7, channel_name: 'eski', channel_deleted: 1 }, {}),
    'Silinmiş kanal (eski)'
  );
});

test('overview sekli uye girdisi: analyticsMemberLabel @ad / sakin fallback doner (last_active sizmaz)', () => {
  // Overview'da top-members widget'i yok; uye sekli yine de ayni kopruden gecmeli.
  assert.equal(analyticsMemberLabel({ user_id: USER, total: 9, last_active: '2026-01-01' }, [{ id: USER, username: 'ayse' }]), '@ayse');
  const fallback = analyticsMemberLabel({ user_id: USER, total: 9, last_active: '2026-01-01' }, []);
  assert.equal(fallback, '@kullanıcı-1456');
  assert.ok(!fallback.includes('2026-01-01') && !fallback.includes(USER));
});

test('OverviewPage top_channels analyticsLabels ile bagli, ham mention yok; sayi/sira korunur', () => {
  assert.match(overviewSource, /import \{ analyticsChannelLabel \} from '\.\.\/utils\/analyticsLabels'/);
  assert.match(overviewSource, /const \{ activeGuildId, guilds, channelMap \} = useContext\(GuildContext\)/);
  assert.match(overviewSource, /\{analyticsChannelLabel\(entry, channelMap\)\}/);
  assert.ok(!overviewSource.includes('<#{entry'), 'ham <#channel_id> kalmamali');
  assert.ok(!overviewSource.includes('&lt;#'), 'ham <#...> metni kalmamali');
  // Sayim ve sira aynen: map sirasi degismez, total overview.channel_messages ile gosterilir.
  assert.match(overviewSource, /stats\.top_channels\.map\(/);
  assert.match(overviewSource, /t\('overview\.channel_messages', \{ count: Number\(entry\.total \|\| 0\)\.toLocaleString\(locale\) \}\)/);
});
