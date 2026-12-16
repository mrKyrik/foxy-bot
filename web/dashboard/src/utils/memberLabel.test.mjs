import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  memberDisplayLabel,
  extractInviterId,
  inviterDisplayLabel,
  rewriteInviteDetailText,
  resolvedInviteDetailText,
} from './memberLabel.js';
import { setLocale, loadLocale } from '../i18n/i18n.js';

setLocale('tr');

const INVITER = '93234036876765247660';
const MEMBERS = [{ id: INVITER, username: 'davetci', avatar: 'abc' }];
// Owner ekran görüntüsündeki birebir kayıt metni (Events/invites.py invite_use_text).
const OWNER_TEXT = `Davetle Katıldı\nDavet Eden: <@${INVITER}> (\`${INVITER}\`)\nKod: uRe78sNcgX`;

// -- memberDisplayLabel (analytics köprüsüyle aynı kural) -------------------

test('üye: /discord-members şekli ({id, username}) ile "@<username>"', () => {
  const label = memberDisplayLabel({ user_id: INVITER, total: 9 }, MEMBERS);
  assert.equal(label, '@davetci');
  assert.ok(!label.includes('<@'));
  assert.ok(!label.includes(INVITER));
});

test('üye: normalize edilmiş {id, name} ve {members:[...]} sarmalayıcısı da çözülür', () => {
  assert.equal(memberDisplayLabel(INVITER, [{ id: INVITER, name: 'can' }]), '@can');
  assert.equal(
    memberDisplayLabel({ user_id: INVITER }, { members: [{ id: INVITER, username: 'zeynep' }] }),
    '@zeynep'
  );
  assert.equal(memberDisplayLabel({ user_id: INVITER, username: 'direkt' }, []), '@direkt');
});

test('üye: listede olmayan üye -> "@kullanıcı-<ilk4>" fallback\'i, ham <@id> yok', () => {
  const label = memberDisplayLabel({ user_id: INVITER }, [{ id: '111', username: 'baska' }]);
  assert.equal(label, '@kullanıcı-9323');
  assert.ok(!label.includes('<@'));
  assert.ok(!label.includes(INVITER));
  assert.equal(memberDisplayLabel({ user_id: INVITER }, undefined), '@kullanıcı-9323');
  assert.equal(memberDisplayLabel({ user_id: INVITER }, []), '@kullanıcı-9323');
});

test('üye: adı id\'ye düşen kayıt gerçek ad sanılmaz; idsiz girdi Bilinmeyen Kullanıcı', () => {
  assert.equal(memberDisplayLabel({ user_id: INVITER }, [{ id: INVITER }]), '@kullanıcı-9323');
  assert.equal(memberDisplayLabel({}, []), 'Bilinmeyen Kullanıcı');
  assert.equal(memberDisplayLabel(null, null), 'Bilinmeyen Kullanıcı');
});

// -- extractInviterId --------------------------------------------------------

test('extractInviterId: yapılandırılmış inviter_id/invited_by > metindeki mention', () => {
  assert.equal(extractInviterId({ inviter_id: '42', details: OWNER_TEXT }), '42');
  assert.equal(extractInviterId({ invited_by: '43' }), '43');
  assert.equal(extractInviterId({ details_obj: { inviter_id: '44', text: OWNER_TEXT } }), '44');
  assert.equal(extractInviterId({ details: OWNER_TEXT }), INVITER);
  assert.equal(extractInviterId(OWNER_TEXT), INVITER);
  assert.equal(extractInviterId('Davetle Katıldı, davet eden yok'), null);
  assert.equal(extractInviterId(null), null);
  assert.equal(extractInviterId({}), null);
});

// -- inviterDisplayLabel -----------------------------------------------------

test('davet eden: log kaydında member listesinden "@<username>" (username=invitee kullanılmaz)', () => {
  // Logun kök username alanı davet edilendir; davet eden adıyla karıştırılmamalı.
  const log = { user_id: '555', username: 'katilan', details: OWNER_TEXT };
  assert.equal(inviterDisplayLabel(log, MEMBERS), '@davetci');
  assert.equal(inviterDisplayLabel(INVITER, MEMBERS), '@davetci');
  assert.equal(inviterDisplayLabel(OWNER_TEXT, MEMBERS), '@davetci');
});

test('davet eden: inviter_name snapshot\'ı üye ayrılsa bile adı yaşatır', () => {
  const log = {
    details_obj: { inviter_id: INVITER, inviter_name: 'eskiuyelik', text: OWNER_TEXT },
    details: OWNER_TEXT,
  };
  assert.equal(inviterDisplayLabel(log, []), '@eskiuyelik');
  assert.equal(inviterDisplayLabel({ inviter_id: INVITER, inviter_name: 'kokad' }, []), '@kokad');
});

test('davet eden: çözülemezse sakin fallback — ham mention/tam id yok', () => {
  const log = { details: OWNER_TEXT };
  const label = inviterDisplayLabel(log, []);
  assert.equal(label, '@kullanıcı-9323');
  assert.ok(!label.includes('<@'));
  assert.ok(!label.includes(INVITER));
  assert.equal(inviterDisplayLabel({}, MEMBERS), 'Bilinmeyen Kullanıcı');
  assert.equal(inviterDisplayLabel(null, MEMBERS), 'Bilinmeyen Kullanıcı');
  assert.equal(inviterDisplayLabel('metin, mention yok', MEMBERS), 'Bilinmeyen Kullanıcı');
});

// -- rewriteInviteDetailText (INVITE USE kartı: çift id tekrarı kalkar) -----

test('davet metni: "<@id> (`id`)" çifti tek "@username" olur, kod korunur', () => {
  const out = rewriteInviteDetailText(OWNER_TEXT, MEMBERS);
  assert.equal(out, 'Davetle Katıldı\nDavet Eden: @davetci\nKod: uRe78sNcgX');
  assert.ok(!out.includes('<@'));
  assert.ok(!out.includes(INVITER));
  assert.ok(!out.includes('`'));
});

test('davet metni: üye bulunamazsa çift id tek sakin fallback\'e iner', () => {
  const out = rewriteInviteDetailText(OWNER_TEXT, []);
  assert.equal(out, 'Davetle Katıldı\nDavet Eden: @kullanıcı-9323\nKod: uRe78sNcgX');
  assert.ok(!out.includes('<@'));
  assert.ok(!out.includes(INVITER));
});

test('davet metni: tekil mention ve <@!id> biçimi de çözülür; mentionsız metin aynen kalır', () => {
  assert.equal(rewriteInviteDetailText(`Katıldı: <@${INVITER}>`, MEMBERS), 'Katıldı: @davetci');
  assert.equal(rewriteInviteDetailText(`Katıldı: <@!${INVITER}>`, MEMBERS), 'Katıldı: @davetci');
  assert.equal(rewriteInviteDetailText('Kod: uRe78sNcgX', MEMBERS), 'Kod: uRe78sNcgX');
  assert.equal(rewriteInviteDetailText('', MEMBERS), '');
});

// -- resolvedInviteDetailText (iki yüzeyin ortak köprüsü) --------------------

test('resolvedInviteDetailText: details_obj.text üzerinden, snapshot ipucuyla çözer', () => {
  const historical = { details_obj: { text: OWNER_TEXT }, details: OWNER_TEXT };
  assert.equal(
    resolvedInviteDetailText(historical, MEMBERS),
    'Davetle Katıldı\nDavet Eden: @davetci\nKod: uRe78sNcgX'
  );
  const snapshot = {
    details_obj: { inviter_id: INVITER, inviter_name: 'eskiuyelik', text: OWNER_TEXT },
    details: OWNER_TEXT,
  };
  assert.equal(
    resolvedInviteDetailText(snapshot, []),
    'Davetle Katıldı\nDavet Eden: @eskiuyelik\nKod: uRe78sNcgX'
  );
  assert.equal(resolvedInviteDetailText(null, MEMBERS), '');
  assert.equal(resolvedInviteDetailText({}, MEMBERS), '');
});

test('en locale: etiketler panel dilini izler', async () => {
  setLocale('en');
  await loadLocale('en');
  assert.equal(memberDisplayLabel({ user_id: INVITER }, MEMBERS), '@davetci');
  assert.equal(memberDisplayLabel({ user_id: INVITER }, []), '@user-9323');
  assert.equal(inviterDisplayLabel({ details: OWNER_TEXT }, []), '@user-9323');
  assert.equal(
    rewriteInviteDetailText(OWNER_TEXT, MEMBERS),
    'Davetle Katıldı\nDavet Eden: @davetci\nKod: uRe78sNcgX'
  );
  setLocale('tr');
});

// -- Wiring: iki yüzey de aynı köprüyü + /discord-members fetch'ini kullanır --

const here = dirname(fileURLToPath(import.meta.url));
const readSrc = (rel) => readFileSync(join(here, rel), 'utf8');

test('wiring: InviteLogPage üyeleri /discord-members\'tan çekip tooltip\'te çözer', () => {
  const src = readSrc('../pages/InviteLogPage.jsx');
  assert.match(src, /from '\.\.\/utils\/memberLabel'/);
  assert.match(src, /resolvedInviteDetailText\(/);
  assert.match(src, /discord-members\/\$\{activeGuildId\}/);
  assert.match(src, /normalizeMembers\(/);
  // Ham details basımı (çözülmemiş mention+id çifti) geri dönmemeli.
  assert.ok(!src.includes('{ev.details ||'));
});

test('wiring: UserLookPanel RECENT ACTIVITY kartı aynı köprüyü kullanır', () => {
  const src = readSrc('../components/UserLookPanel.jsx');
  assert.match(src, /from '\.\.\/utils\/memberLabel'/);
  assert.match(src, /resolvedInviteDetailText\(/);
  assert.match(src, /discord-members\/\$\{activeGuildId\}/);
  assert.match(src, /normalizeMembers\(/);
});
