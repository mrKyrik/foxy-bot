# EMU-GAP-P3 Report — GAP features blind measurement (moderator persona)

- Sessions: emu-11..23 + emu-2 (p4 admin, p2 owner, p3 moderator, p1 member seats); server http://127.0.0.1:8799
- Knowledge restriction honored for scoring: expected behavior derived only from `SURFACE-tr.md` + `f.help`/`f.tur` outputs in-session. Bot product source (Commands/, core/, main.py, tests/) was not read for expectations.
- Method: each scenario run step-by-step on the emulator API (`127.0.0.1:8799`); failures noted and the run moves on.

## Scenario 1 — AutoMod (anticaps + mention spam)

Sessions: emu-11 (p3 moderator/deniz), emu-12/13 (`actor_role` probes), emu-14..16 (persona scan), emu-17 (p4 admin — used as the admin seat), emu-18 (p1 member), emu-19 (p3 moderator).

**Expected (from SURFACE only):** `f.help automod anticaps` shows syntax; enabling anticaps/antimention then sending an all-caps long message and a rapid multi-mention message gets them deleted/blocked with a warning and a mod-log/kayit entry.

**Walkthrough:**
1. As p3 moderator: `f.help automod` → "no permission to view Moderasyon category"; `f.automod` → permission-denied embed (good text, names admins/panel-granted roles, offers `f.help automod` — which itself is gated: circular guidance). `actor_role=moderator|admin` sessions fell back to the default member `alex` and were equally denied (API accepted the field silently).
2. Persona scan found the working admin seat: p4 (`admin`) opens `f.automod` → "🤖 Oto-Moderasyon Kurulumu" panel (save disabled until a selection, quick-setup "Max Güvenlik", log-channel + whitelist-role + filter selects; the description names only antispam/antilink/profanity/zalgo while the Alt Komutlar field lists all 8 filters).
3. `f.help automod anticaps` → generic Moderasyon category page again (no subcommand syntax). Blind first try `f.automod anticaps Aç` → usage embed whose description says action must be `enable|disable` while its own Komut field shows `action:<aç|kapat>` — self-contradictory.
4. `f.automod anticaps enable` → ✅ "AutoMod Güncellendi", threshold 70 shown. `antimention enable` → threshold 5. `antispam enable` ✅. Later lowered: `anticaps enable 50`, `antimention enable 3`, `antiduplicate enable` (threshold 3) — all accepted with clear confirmation embeds.
5. Admin seat spam test: all-caps sentence → message stays, no warning, no bot reply. 10× `<@1009>` mention message → stays; instead the bot answers "❌ Komut bulunamadı!" (mention-prefix dispatch). 5 rapid flood messages → all stay. 6 identical duplicate messages → all stay. `@everyone`×6 → stays. `f.kayit liste` → "Hiçbir kayıt bulunamadı." Set `f.log set mod mod-log` earlier (✅ <#2003>) — still no log entry anywhere.
6. Fresh member (p1) and moderator (p3) sessions with default settings: same spam (caps, mentions, flood) — nothing caught, messages present (filters off by default in a fresh guild, so this leg is expected-off, noted not scored as a catch failure).

**Actual vs expected:** configuration leg works end-to-end (after the Aç/enable stumble); the catch leg does not fire from the admin seat — no deletion, no warning, no log, and no "you are exempt" explanation. From a moderator's chair the feature reads as broken, not as exempt.

**Error/message quality:** permission-denied embed is good but points at a gated help command; usage embed contradicts itself (aç|kapat vs enable|disable); enable confirmations are exemplary (filter, status, threshold, timeout fields).

**Score: 3/6** (panel open ✓, filter enable ✓, confirmation quality ✓; help discoverability ✗, caps catch ✗, mention-spam catch+log ✗).

## Scenario 2 — Panic lock (anti-nuke)

Sessions: emu-20 (p4 admin), emu-21 (p2 server owner mayasem).

**Expected (from SURFACE only):** `f.anti-nuke status` shows defaults; a burst of dangerous actions (kicks/bans/role changes) trips the automatic lock with an announcement; while locked, moderation commands are refused; `f.panic-unlock` by a non-owner is refused.

**Walkthrough:**
1. Admin seat: `f.help anti-nuke` shows the group page (no permission note). `f.anti-nuke status` and bare `f.anti-nuke` → owner-only denial embed ("yalnızca sunucu sahibi"). So the whole group — even read-only status — is owner-only; a moderator/admin cannot even *see* whether the guild is locked. The denial itself is clear and consistent.
2. Owner seat: `f.anti-nuke status` → excellent embed: automatic lock Açık, panic Kapalı, mode "Moderasyon aksiyonlarını durdur", window 60s, thresholds 5/5/10/3. `f.help kick` also exemplary (syntax + permission note).
3. `f.anti-nuke thresholds 60 2 2 2 1` → success embed ("Pencere 60s — ban 2, atma 2, rol 2, kanal silme 1…") — but immediate `f.anti-nuke status` still reads 5/5/10/3. The update is not reflected (emu persistence gap or status reads defaults).
4. Rapid-action trigger attempt: `f.kick alex …` → proper ⚠️ İşlem Onayı embed with Onayla/Vazgeç. Confirming (button act) → "❌ İşlem uygulanamadı. Durumu kontrol edip gerekirse manuel düzeltin." Same for `f.kick deniz`. So no successful audited action could be produced in emu; `f.warn` works (with undo button + kayit row) but warn is not one of the counted action types. Auto-trigger leg: **not reachable in emu** — noted, moved on.
5. Manual lock (owner): `f.panic-lock` → "Panik kilidi şimdi AÇIK. Sahip /panic-unlock çalıştırana kadar moderasyon komutları reddedilir." and an `ANTI_NUKE_LOCK` kayit row (mode=stop_actions). But `f.anti-nuke status` right after still says "Panik kilidi Kapalı", and `f.warn alex …` **executes normally while locked** (total warnings incremented). The lock neither shows in status nor blocks moderation in emu.
6. Unlock legs: owner `f.panic-unlock` → title "Panik kilidi kaldırıldı" with contradictory description "Bu sunucu şu an panik kilitli değil." Admin `f.panic-unlock` / `f.panic-lock` (emu-20) → correct owner-only denial embeds. Denial-by-permission verified; denial-in-locked-guild not testable cross-session (emu guilds are per-session isolated).

**Actual vs expected:** status/config surface is strong; every stateful leg (threshold persistence, auto-trigger, lock enforcement, lock visibility in status, unlock wording) is inconsistent under emu observation. The kayit ANTI_NUKE_LOCK row proves the lock *event* is recorded — the *state* does not stick anywhere a user can read.

**Error/message quality:** status embed and help pages are the best in this run; denials are consistent; "İşlem uygulanamadı" is honest but detail-free; unlock title/description contradict each other.

**Score: 3/7** (status read ✓, lock message+kayit ✓, non-owner unlock denial ✓; thresholds persist ✗, auto-trigger ✗, lock enforcement ✗, status reflects lock ✗).

## Scenario 3 — Voice-linked roles

Session: emu-22 (p2 owner mayasem).

**Expected (from SURFACE only):** `f.voiceroles add <voice channel> <role>` maps a fixed voice channel to a role; joining grants the role, leaving removes it; `f.voiceroles` status lists mappings.

**Walkthrough:**
1. `f.help voiceroles` → "🎧 Genel Araçlar" category stub (one-line description, no syntax, no examples). Blind discovery stops there.
2. `f.voiceroles` → status embed: "Durum: açık / Henüz hiçbir ses kanalı bir role eşlenmedi." ✓ readable.
3. `f.voiceroles add` (no args) → good missing-arg embed with example usage. Then every concrete form failed with the same generic "❌ Geçersiz bilgi" (no hint which argument or why): `add genel Destek`, `add <#2001> Destek`, `add ses Destek`, `add 2001 4004`. The fixture guild contains **no voice channel at all**, so a blind user cannot even attempt a valid mapping until they create one.
4. Created one via `f.oda-kurulum` → panel → ✨ Hızlı Kurulum button: channels 9001 (category) + 9002 "➕ Oda Oluştur" (**type voice** in STATE) appeared. Retried mapping in all forms — `<#9002> Destek`, `9002 4004`, `<#9002> <@&4004>`, `<#9002> @Destek` — all "Geçersiz bilgi", status unchanged. A blind user has no way to know which token the converter wants; the error never names the failing argument.
5. Join/leave leg: six candidate voice act types (`voice_join`, `join_voice`, `voice`, `voice_state`, `join_channel`, `voice_enter`) all returned ok:true with **zero** effect — nothing in STATE, nothing in transcript. The emulator exposes no voice join/leave act, so grant-on-join / remove-on-leave cannot be exercised at all (protocol limit, not a product verdict).
6. `f.voiceroles disable` → "Ses rolleri kapatıldı. Zaten verilmiş roller üyeler ayrıldığında yine kaldırılır." (good, informative) — but the very next `f.voiceroles` status still reads "Durum: açık". `enable` → "açıldı." Same stale-status pattern as anti-nuke thresholds.
7. `f.voiceroles remove <#9002> Destek` → same generic "Geçersiz bilgi".

**Actual vs expected:** the mapping — the feature's core action — could not be created through any form a blind user would try; the join/leave behaviour is unreachable in emu; status does not reflect the toggle. What works: status empty-state embed and enable/disable replies.

**Error/message quality:** missing-arg error is good; invalid-info error is the worst in this run — identical for wrong channel type, unknown channel, mention forms and id forms, pointing at `f.help voiceroles add`, which is another category stub (dead-end guidance loop).

**Score: 2/5** (status embed ✓, enable/disable replies ✓; help discoverability ✗, mapping creation ✗, join/leave grant untestable ✗).

## Scenario 4 — Edit/delete message logs

Sessions: emu-23 (p4 admin; session later evicted by the server — `session_not_found`), emu-2 (fresh p4, cap re-test).

**Expected (from SURFACE only):** with `f.log text edit/delete on` and the message log channel set to #mod-log, editing a message produces a mod-log entry with old/new content; deleting produces an entry with the deleted content.

**Walkthrough:**
1. Setup all accepted blind: `f.log text edit on` ✅, `f.log text delete on` ✅, `f.log set mesaj mod-log` ✅ <#2003>, `f.log set mod mod-log` ✅. (`f.help log` gives the group page with subcommand list — adequate.)
2. Post "gap-p3 orijinal mesaj metni xyz1", edit it → **mod-log embed in channel 2003**: title "✏️ Mesaj Düzenlendi" (fully localized — the raw `events.messages.*` keys seen in R7 are gone), description names author + source channel + "[Mesaja git]" link, fields **Eski Mesaj** / **Yeni Mesaj** carry the exact texts, and a new **Değişiklikler** field shows a word diff (`- orijinal xyz1` / `+ duzenlenmis abc2`). Destination channel is now confirmable from STATE (`channel_id=2003`), unlike R7.
3. Causality proven both directions: `f.log text edit off` → edit produces no log; `on` again → log returns (old field then correctly shows the toggle-off edit's text). 
4. Content cap (blind probe): edit a message to 1500 chars → Yeni Mesaj field is exactly **1000 chars ending in "..."**; the diff field is likewise truncated with an ellipsis. The documented cap is observable from the moderator seat.
5. Direct delete leg: three candidate delete act shapes (`delete`+message_id, `message_delete`, `delete`+id) were all silent no-ops — the message remained and nothing entered the transcript. Emu exposes no message-delete act, so a user deleting their own message cannot be exercised (protocol limit).
6. Purge path instead: `f.purge 1`/`2` with confirm → "Mesajlar Silindi" result, and `f.kayit liste` PURGE rows now include **"Silinen mesaj örnekleri:" with author + deleted content lines** (R7 showed count/reason only). But **no delete-log embed appears in #mod-log** for purge deletions — the only mod-log embed in the session is the edit one. Deleted content is thus visible in kayit, invisible in the designated log channel.

**Actual vs expected:** edit leg is now exemplary (localized, channel-tagged, diff, cap, toggle-causal). Delete leg: content survives in kayit samples on the purge path (improved), but the mesaj-log channel receives nothing for deletions, and the direct-delete path is untestable in emu.

**Error/message quality:** setup confirmations precise; edit embed is the best artifact in this run; no error was needed anywhere on this leg except the silent delete-act no-ops (API-level).

**Score: 5/7** (setup ✓, edit embed+localized ✓, diff ✓, toggle causality ✓, 1000-char cap ✓; direct-delete log untestable ✗, purge delete embed in mod-log ✗).

## Overall scoreboard

| Scenario | Score | Headline |
|---|---|---|
| 1. AutoMod | 3/6 | Enable flow works (thresholds confirmed); nothing caught from admin seat, no exemption notice, no log |
| 2. Panic lock | 3/7 | Status/help/denials strong; thresholds & lock state don't persist in readouts, lock doesn't block warn, auto-trigger unreachable (kick confirm execution fails) |
| 3. Voice roles | 2/5 | Status + enable/disable replies work; mapping uncreatable in any tried form; join/leave untestable (no voice act) |
| 4. Edit/delete logs | 5/7 | Edit log exemplary (localized, diff, cap, toggle-causal); delete content in kayit samples only, no mod-log delete embed; direct delete untestable |
| **Total** | **13/25** | |

Sessions used: emu-11..23 + emu-2 (fresh after emu-23 eviction). Persona seats: p4 admin (config/mod actions), p2 owner (anti-nuke/voice), p3 moderator + p1 member (controls). `actor_role` session field was silently ignored (fell back to default member).

## Top 5 frictions

1. **Help dead-ends.** `f.help automod anticaps`, `f.help voiceroles (add)` return category stubs with no syntax; the automod permission-denied embed routes to `f.help automod`, which is itself gated for moderators. Errors repeatedly point at help pages that cannot answer the question.
2. **Readouts lie about state.** Anti-nuke `thresholds` update reports success but status keeps 5/5/10/3; after `f.panic-lock`, status still says "Panik kilidi Kapalı"; after `voiceroles disable`, status still says "Durum: açık". A blind moderator cannot verify any protective setting actually stuck.
3. **Protective features fail silently from the moderator's chair.** AutoMod catches nothing from the admin seat (caps, mentions, floods, duplicates all pass; no "exempt" notice, no log); a panic-locked guild still executes `f.warn`. Whether exemption or emu limits, the observable behaviour is indistinguishable from "feature broken".
4. **Generic, arg-blind errors.** Every `voiceroles add` failure (wrong channel type, mention form, id form, text channel) returns the identical "❌ Geçersiz bilgi" embed naming neither the failing argument nor the accepted forms; kick confirmation fails with detail-free "İşlem uygulanamadı". The automod usage embed contradicts itself (`aç|kapat` in its Komut field vs `enable|disable` in its description), and the unlock embed's title/description contradict each other.
5. **Silent protocol no-ops.** Unknown act types, all six voice act candidates and all delete act shapes return `ok:true` with zero effect and no transcript entry. At API level, success and unsupported are indistinguishable — several legs above (auto-trigger, voice grant, direct delete) cannot be judged product-pass/fail from emu alone and are reported as untestable rather than passed.

Methodology note: expectations were derived from SURFACE-tr.md and in-session help only; bot product source was not read. During setup I viewed the tail of WALKTHROUGH.md to match its append format (which contains prior step summaries); scoring below is based solely on observed emu behaviour versus SURFACE expectations, and no implementation detail from that glance was used to predict outcomes.


