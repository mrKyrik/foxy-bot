import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

// flow20 data-map (discord-members paged API adoption):
// GET /api/discord-members/{guild} with q/limit/offset returns the paged
// envelope; without params it returns the legacy bare first-1000 list.
// Per-consumer classification of the remaining bare-list consumers:
// - UserLookPanel: label resolution BY ID only (inviter id parsed from
//   invite log text -> resolvedInviteDetailText). No member search/select.
// - AnalyticsPage: label resolution BY ID only (top_members user_id ->
//   analyticsMemberLabel). No member search/select.
// - InviteLogPage: label resolution BY ID only (inviter id in tooltip ->
//   resolvedInviteDetailText). No member search/select.
// Paged q is a NAME search: it cannot help when the name is exactly what
// is missing and only the id is known. Offset-walking every page would
// multiply the server-side upstream walk (up to 10 pages per request)
// for a best-effort cosmetic label, so all three deliberately stay on
// the bare legacy call — pinned here so a future fake "migration" to
// q-search on these pages fails loudly instead of silently changing
// which members' labels resolve. SettingsPage's member fetch is a
// separate worker's remainder this wave and is not pinned here.
// normalizeMembers already tolerates both shapes (bare list and
// {members} envelope), covered functionally in memberLabel.test.mjs.

const here = dirname(fileURLToPath(import.meta.url));
const read = (rel) => readFileSync(join(here, rel), 'utf8');

const CONSUMERS = [
  {
    rel: '../components/UserLookPanel.jsx',
    labelHelper: 'resolvedInviteDetailText',
  },
  { rel: 'AnalyticsPage.jsx', labelHelper: 'analyticsMemberLabel' },
  {
    rel: 'InviteLogPage.jsx',
    labelHelper: 'resolvedInviteDetailText',
  },
];

for (const { rel, labelHelper } of CONSUMERS) {
  test(`${rel}: label-by-id consumer stays on the bare legacy call (flow20 data-map)`, () => {
    const src = read(rel);
    // The documented disposition travels with the fetch site.
    assert.ok(src.includes('flow20 data-map'), `${rel}: flow20 data-map note present`);
    // Exactly one discord-members fetch, with no paged params attached.
    const memberCalls = src.match(/discord-members\/\$\{activeGuildId\}[^\n]*/g) || [];
    assert.equal(memberCalls.length, 1, `${rel}: one discord-members call`);
    assert.ok(
      !/[?&](q|limit|offset)=/.test(memberCalls[0]),
      `${rel}: bare call carries no q/limit/offset params`
    );
    // Both payload shapes still flow through the shared normaliser, and
    // the members state is consumed only by the by-id label helper.
    assert.match(src, /normalizeMembers\(/, `${rel}: normalizeMembers used`);
    assert.ok(src.includes(labelHelper), `${rel}: ${labelHelper} label helper used`);
  });
}

test('none of the three label consumers grew a member search/select surface', () => {
  for (const { rel } of CONSUMERS) {
    const src = read(rel);
    assert.ok(
      !/SearchableSelect|filterMembers\(/.test(src),
      `${rel}: no picker-style member search was bolted onto a label consumer`
    );
  }
});
