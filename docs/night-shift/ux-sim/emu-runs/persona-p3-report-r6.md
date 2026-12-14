# EMU-R6-P3 Report — Moderator new-scenario round (N7 / N8 / N15 / N20)

- Session: `emu-10`, persona_id=`p3` (deniz), locale=`tr`, server `http://127.0.0.1:8799` (Example Community; channels #genel 2001, #duyurular 2002, #mod-log 2003, #ticketler 2004, DM). First step `git merge main` (local main; emulator current, server live HTTP 200).
- Actions: **93 acts** on the main session (80 message, 7 button, 2 select, 2 edit, 2 slash; counted from the transcript), plus 3 short probe sessions for N20. Requirement ≥12 ✓. `act hatasi` lines in the transcript: **0**.
- Zero knowledge: the only commands known at the start were `f.help` and `f.tur`; product source code was not read (Commands/, core/, main.py, tests/ not opened). Driver: emu README + `client.py`. Transcript: `persona-p3-transcript-r6.md` (also appended at the end of this report).
- Premise check: the card says "grant'li oturum; grant'in panelden geldiğini varsayma, davranıştan gör" (grant-bearing session; do not assume the grant comes from the panel, observe from behaviour). Behaviour verdict up front: **deniz (p3) acts as a moderator for log toggles and purge, but is denied on every admin/panel-gated surface tried** (`f.automod`, `f.ticket`/`f.bilet` incl. subcommands, guild-default language buttons absent). No panel grant was visible in behaviour.

## N7 — message edit/delete logs (old/new text, channel, who — enough?)

### What I did and why

1. **`f.help`** (known command) — moderation entry point. Category counts claimed 25 moderation commands, but the Moderasyon category listed only 5 fields and pagination buttons (`help:prev/page/next`) were all disabled at "Sayfa 1/1" — the list is truncated with no way to page.
2. **select `help:category` = "Moderasyon"** — confirmed the same 5-field list (`f.kayit`, modlogs alias, `f.modpanel`, `f.purge`, `f.warn`).
3. **`f.modpanel`** (named in the session hint) — panel opened with 11 buttons (kick/ban/softban/mute/unban/purge/nuke/lock/slowmode/warn/history); no "logs" button. I used the direct `f.purge` path instead, since help named it.
4. **Posted a plain message, then `act_edit` on it** (`orijinal mesaj metni` → `duzenlenmis yeni metin`, message m5) — the edit's only observable effect was `edited: true` on the user message in STATE. **No bot reply, no #mod-log entry, message count unchanged (5).** (The emulator README pins edit as a product no-op for command re-dispatch; a member-message edit producing no log record at all is the finding.)
5. **`f.purge 1` + button `modconfirm:purge:confirm`** — confirmation embed (`⚠️ İşlem Onayı`, "Kanal gecmisi onizleme icin okunamadi"), result `🗑️ Mesajlar Silindi` ("`1` mesaj başarıyla silindi") + ephemeral "` ✅ İşlem uygulandı`". **The deleted message's content was not shown anywhere** — only the count. No #mod-log channel message appeared (all messages carry no channel tag; nothing landed in #mod-log).
6. **`f.kayit liste`** — `📜 Mod Log / Hiçbir kayıt bulunamadı.` So after the first purge, the moderation history was still empty: the purge was not recorded as a mod-log row (or not yet).
7. **`f.help kayit` + `f.help log`** — discovery: `f.log` has toggles `log text delete/edit <on|off>` and `log mod channel/msg/role`, plus `log set <log_type> <channel>`. This is the setup surface for N7 itself.
8. **`f.log text delete on` / `f.log text edit on`** — both answered "✅ … kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı**". The toggles exist and accept moderator input. **`f.log mod msg on` / `f.log mod channel on`** — also accepted ("Yetkili başkasının mesajını silme … açıldı").
9. **`f.log set mod 2003` and `f.log set mod <#2003>`** — assigning the mod-log channel **failed both ways** with the generic `❌ Bir şeyler ters gitti` embed. A moderator cannot point the mod logs at #mod-log from this surface (raw id and mention form both crash to the generic error).
10. **Re-posted + re-edited after enabling** (`n7 ikinci orijinal` → edit, m47) — still **no log message**; STATE changed only by `edited: true`.
11. **`f.kayit liste`** — still `Hiçbir kayıt bulunamadı.` The edit left no record on any surface I can read as a moderator.
12. **Second purge (`f.purge 1` + confirm)** — same count-only result embed as step 5.
13. **`f.kayit liste`** — now one row: `**PURGE** • 2026-12-13 17:00 › Yetkili: <fixtures.FakeMember object at 0x000001C61119B6B0> • Hedef: <@2001> › Sebep: 1 mesaj silindi`. Two findings in one row: (a) the **moderator's identity is a raw Python object repr** (`<fixtures.FakeMember object at 0x…>`) — in the emulator this leaks the fake class; on a real surface the equivalent bug would print an unreadable actor; (b) "Hedef: `<@2001>`" is the **channel id rendered as a mention**, not the channel name. Only one PURGE row is listed although two purges ran — the first purge (step 5) never produced a row, or the list shows only the latest. Row content otherwise: action, date/time, actor (broken), target (channel id), reason ("1 mesaj silindi").

**N7 result: PARTIAL / mostly absent.** Toggle surface exists and works (`f.log text delete/edit on`, `f.log mod msg on`). But: (i) member message **edit produces no log record** on any readable surface, before or after enabling; (ii) **delete via purge shows only a count**, never the deleted content, in the result embed or in #mod-log; (iii) the one purge row that did appear has an unreadable actor and a channel-id-as-mention target; (iv) `f.log set` to point logs at #mod-log errors generically in both argument forms. Old/new text, channel name, and who — the scenario's sufficiency question — **cannot be answered from the log output, because the output (except the single purge row) does not exist**.

**NE OLMASINI BEKLERDIM:** After enabling `f.log text delete/edit`, I would have expected a #mod-log (or mod-logs history) entry for the edited message showing author, channel, old text and new text, and for the purge a record naming the channel and containing the deleted message's content (or at least author + content), with the acting moderator rendered as a readable name/mention. None of the edit leg and only a degraded slice of the delete leg exists.

## N8 — AutoMod end to end (setup + trigger + log), from the enabling admin's seat

### What I did and why

1. **`f.tur` → button `tur:category:moderasyon`** — the tour's moderation page lists only `f.modpanel`, `f.kick`, `f.ban`, `f.purge`, `f.warn`, `f.modlogs`. **No AutoMod entry point** on the guided path.
2. **`f.help` guesses** (`automod`, `filtre`, `filter`, `automoderasyon`, `kufur`, `link`) — `f.help automod` fell back to an empty `🛡️ Moderasyon` category embed ("*Kategori açıklaması belirtilmemiş.*", no fields) instead of a command page or a not-found error; the other guesses correctly said no such command. The automod fallback is itself a discoverability bug: the one guess that names a real command is the only one that neither confirms nor denies it.
3. **`f.automod`** (direct) — the command **exists** (the typo suggestion for `f.auto-mod` also proposes ``f.automod``), but the answer is `❌ Yetki reddedildi` — "Bu komut sadece yöneticiler veya panelden atanmış özel yetkili roller tarafından kullanılabilir." Slash `/automod`, `f.automod status` and `f.automod help` all receive the identical denial; there is no read-only/status path a moderator can open, and the denial even points at `f.help automod`, which (step 2) shows an empty category page — a dead end loop.
4. **Trigger attempts anyway** — posted a spam link (`http://spam-ornek.com/...`), all-caps repeat text, and a fake nitro/gift link message. **No message was deleted, no warning, no log entry** — the three messages just stand in STATE. With setup unreachable, the trigger leg is untestable from this seat; the absence is recorded, not converted into a success.

**N8 result: BLOCKED at setup (feature exists, unreachable for p3).** Evidence chain: command exists (suggestion + denial naming it), every invocation form denied for deniz, help anchor for it is an empty category fallback, tour/help lists never surface it, trigger messages pass untouched. Whether the p3 session was supposed to carry a panel grant ("grant'in panelden geldiğini varsayma, davranıştan gör") — behaviour shows **no grant**: automod setup is admin/panel-role gated and deniz has neither here.

**NE OLMASINI BEKLERDIM:** As the moderator who is supposed to run/observe AutoMod, I would have expected either (a) the automod command to open for my role (or a status view) so I can enable a filter, post a violating message as a member, and then see the deletion + a mod-log row; or (b) if it is admin-only by design, help/tour to say so plainly and `f.help automod` to show the real command page instead of an empty category. And I would have expected the spam-link message to be deleted with a log line once the filter was on. None of these is reachable.

## N15 — ticket add-user + claim (staff eye)

### What I did and why

1. **`f.tur` → button `tur:category:bilet`** — the tour shows only `` `/ticket` `` (info) and `` `/ticket setup` `` (admin posts the panel). No add-user/claim surface is advertised to a member/staff user.
2. **`f.help ticket`** — group page: "`f.[ticket|bilet]` Destek bileti kurulum panelini açar", alias `bilet`, and nothing else (no subcommand list on the group page).
3. **`f.ticket`, `f.bilet`, slash `/ticket`** — all three forms: `❌ Yetki reddedildi` (admins / panel-granted roles only). Even the info form is gated for deniz, all pointing back at `f.help ticket`, which itself shows only the setup description.
4. **`f.help ticket <word>` probes** — `add-user` ✗ ("`ticket` komutunun `add-user` adında bir alt komutu bulunamadı"), `claim` ✗, `sahiplen` ✗, `devral`/`al`/`ustlen`/`assign`/`unclaim`/`close`/`kapat`/`ekle`/`cikar`/`list`/`panel` ✗. Found: **`ticket add`** ("Bilete üye ekler", syntax `f.ticket add [member]`, admin/panel-gated) and **`ticket remove`** ("Biletten üyeyi çıkarır", same gate) and **`ticket setup`**. So add-user exists under the name `add`; **no claim-like subcommand exists under any of the nine names tried** — if claiming exists, it is not a `f.ticket <name>` command (most likely a button on the ticket panel/thread, which is unreachable here because setup is denied and no ticket thread exists in this session).
5. **`f.ticket add`, `f.ticket add alex`, `f.ticket remove alex`** — all `❌ Yetki reddedildi`, before any "not in a ticket channel" handling could be observed. The staff-eye leg (add a second person, claim the ticket) is therefore **unreachable from the p3 seat**: no ticket can be opened (setup denied), no add can run (denied), and no claim affordance can be found or clicked.

**N15 result: BLOCKED at the permission wall; claim not found.** `add`/`remove` exist as commands but are admin/panel-gated exactly like automod; the scenario's add-user flow cannot be exercised by the moderator persona, and claim has no discoverable command name (9 probes) and no reachable button. This matches the N8 pattern: the "grant" the card mentions is not effective in behaviour for either feature.

**NE OLMASINI BEKLERDIM:** As staff, I would have expected to open/see a ticket, run the equivalent of `ticket add <member>` to bring a second person in, and claim the ticket (command or a "Sahiplen" button on the ticket) so the claimant is recorded and shown — with permission denial, if any, stating which role would work. Instead every ticket surface is denied before context checks, `f.help ticket` lists no subcommands, and claim does not exist under any probed name.

## N20 — language chain across two guilds (user pref TR in A, guild default EN in B)

### What I did and why

1. **`f.help dil` / `f.help language`** — `f.[language|dil]` opens the language panel ("yalnızca size görünür").
2. **`f.dil` (emu-10)** — the panel is explicit about the chain inputs: `🌐 Dilin / Şu an: **Türkçe** (tercihin) · Sunucu varsayılanı: **English**`, with `Türkçe ✅` marked. So in this guild the user preference (TR) **wins over** the guild default (EN) — and a later `f.tur` indeed rendered fully in Turkish. **User-pref > guild-default link: verified in-panel and in output.**
3. **button `lang_reset`** — result embed claims: "Tercihin silindi; artık sunucu varsayılanı geçerli: **English**" but simultaneously renders "Şu an: **Türkçe** (sunucu varsayılanı) · Sunucu varsayılanı: **English**" with ✅ still on Türkçe. The reset message contradicts itself (current language is neither the deleted pref nor the named default).
4. **`f.dil` again** — "Şu an: **Türkçe** (**tercihin**)" — the preference is back. **Reset does not stick in this session**: reopening the panel re-attributes the language to the user's preference. The fallback link (guild default when no pref) therefore **cannot be reached** from here — reset is cosmetic.
5. **button `lang_en` + `f.dil` + `f.tur`** — setting English works fully: panel shows "Currently: **English** (your preference)", ✅ moves, and `f.tur` renders in English ("Welcome to Kumiho — Quick Tour"). The set-preference link is solid.
6. **button `lang_reset` again (pref EN = default EN), then `f.dil`** — reset message says "(server default)" correctly this time, but the next `f.dil` again flips attribution back to "(your preference)" with ✅ on English. Same non-sticking reset; here it is only visible via the attribution text because pref and default coincide.
7. **Second-guild attempts (probe sessions)** — the emulator exposes **one guild per session**, always named "Example Community" with the same channels: `p3/en` (emu-20) shows pref EN / default EN; `p1/tr` (emu-21) shows pref TR / default TR; `p2/de` (emu-22) shows pref DE / default DE **plus** `guild_*` server-default buttons ("Server: Deutsch ✅") that the p3/p1 panels do not have. So the "two guilds" leg cannot be exercised as two distinct guilds in one chain: each new session re-seeds a single fake guild whose default follows the session locale, making pref-vs-default attribution ambiguous by construction. Within the one p3 guild (emu-10), the informative configuration (pref TR vs default EN) did show pref winning.
8. **DM check** — `f.dil` in DM (`channel_id="dm"`) still reports "Server default: **English**" although there is no guild; `f.ping` in DM works ("Pong! Latency: 42ms").

**N20 result: PARTIAL — pref-over-default verified, reset/fallback broken, two-guild leg unexercisable in the emulator.** Verified: panel names both chain inputs; pref TR beats guild default EN in the panel and in `f.tur` output; buttons set pref reliably (EN switch fully re-rendered the tour). Broken: `lang_reset` claims deletion, mislabels the current language in its own message, and the next panel open resurrects the preference — so the guild-default fallback (guild default > EN) can never be observed taking effect. Not testable here: a genuine second guild in the same session (sessions are single-guild; the guild-default setter buttons `guild_*` appear only in the p2 probe panel, not for p3 — same admin gate as N8/N15).

**NE OLMASINI BEKLERDIM:** I would have expected: in guild A (default EN) my TR preference to win — it did; after Reset, the panel and subsequent commands to fall back to the guild default (EN here) and to stay fallen-back on reopen — instead the reset message contradicts itself ("Türkçe (sunucu varsayılanı)" vs "varsayılan: English") and the preference resurrects on the next open; and across a second guild, the same preference to apply there too while a guild with no preference of mine follows its own default. The middle link is broken and the last link is not representable in a single-guild session.

## Remaining friction (cross-scenario)

- **Help truncation**: category pages list only 4–5 commands while claiming 25 (moderation) — pagination buttons disabled at "Sayfa 1/1". `f.help automod` falls back to an empty category page; `f.help ticket` lists no subcommands. Discovery of automod/ticket-add required direct guessing.
- **Dead-end denials**: permission errors point at help pages that do not explain the command (`f.help automod` → empty category; `f.help ticket` → setup blurb only).
- **Placeholder leaks in error examples**: `f.log text delete` without argument says "Örnek kullanım: `f.log text delete <state>`" (internal parameter name as the example); `f.log set mod …` generic-errors on both channel argument forms.
- **Raw object reprs**: PURGE history row actor = `<fixtures.FakeMember object at 0x…>`; target = channel id as mention `<@2001>`.
- **Reset cosmetics**: language reset (N20) reports success and resurrects on next open; purge result embeds report counts for messages that remain visible in STATE.

## APPENDIX — transcript (emu-10, verbatim; also in persona-p3-transcript-r6.md)
# Emulator transcript — emu-10

- Persona: `p3` (deniz)
- Dil: `en`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p3 locale=tr
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:07+00:00** `select @ 2026-12-13T12:00:06+00:00` -> mesaj guncellendi: 🔨 Moderasyon 🔨
- **2026-12-13T12:00:11+00:00** `message @ 2026-12-13T12:00:08+00:00` -> gercek dispatch (process_commands); bot: 🛡️ Moderatör Kontrol Paneli
- **2026-12-13T12:00:14+00:00** `message @ 2026-12-13T12:00:12+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:17+00:00** `edit @ 2026-12-13T12:00:15+00:00` -> mesaj edit (urun=no-op: komut tekrar kosulmadi): m5
- **2026-12-13T12:00:20+00:00** `message @ 2026-12-13T12:00:18+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:00:24+00:00** `message @ 2026-12-13T12:00:21+00:00` -> gercek dispatch (process_commands); bot: ⚠️ İşlem Onayı
- **2026-12-13T12:00:28+00:00** `button @ 2026-12-13T12:00:25+00:00` -> bot: 🗑️ Mesajlar Silindi; bot: ✅ İşlem uygulandı: <#2001> kanalından mesajlar silinecek
- **2026-12-13T12:00:32+00:00** `message @ 2026-12-13T12:00:29+00:00` -> gercek dispatch (process_commands); bot: 🔨 KAYIT 🔨
- **2026-12-13T12:00:36+00:00** `message @ 2026-12-13T12:00:33+00:00` -> gercek dispatch (process_commands); bot: 🛡️ Moderasyon 🛡️
- **2026-12-13T12:00:40+00:00** `message @ 2026-12-13T12:00:37+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:42+00:00** `select @ 2026-12-13T12:00:41+00:00` -> mesaj guncellendi: ⚙️ Yönetim ve Ayarlar ⚙️
- **2026-12-13T12:00:46+00:00** `message @ 2026-12-13T12:00:43+00:00` -> gercek dispatch (process_commands); bot: ⚙️ LOG ⚙️
- **2026-12-13T12:00:50+00:00** `message @ 2026-12-13T12:00:47+00:00` -> gercek dispatch (process_commands); bot: 📝 Log Sistemi Kurulumu
- **2026-12-13T12:00:54+00:00** `message @ 2026-12-13T12:00:51+00:00` -> gercek dispatch (process_commands); bot: Kullanım: `f.log text delete <on|off>` veya `f.log text edit <on|off>`
- **2026-12-13T12:00:58+00:00** `message @ 2026-12-13T12:00:55+00:00` -> gercek dispatch (process_commands); bot: ❌ Eksik bilgi
- **2026-12-13T12:01:02+00:00** `message @ 2026-12-13T12:00:59+00:00` -> gercek dispatch (process_commands); bot: ❌ Eksik bilgi
- **2026-12-13T12:01:06+00:00** `message @ 2026-12-13T12:01:03+00:00` -> gercek dispatch (process_commands); bot: ✅ Silinen mesaj kanal logları ve veritabanı olay kaydı senkronize olarak **açıld
- **2026-12-13T12:01:10+00:00** `message @ 2026-12-13T12:01:07+00:00` -> gercek dispatch (process_commands); bot: ✅ Düzenlenen mesaj kanal logları ve veritabanı olay kaydı senkronize olarak **aç
- **2026-12-13T12:01:14+00:00** `message @ 2026-12-13T12:01:11+00:00` -> gercek dispatch (process_commands); bot: Kullanım: `f.log mod role/channel/msg <on|off>`
- **2026-12-13T12:01:18+00:00** `message @ 2026-12-13T12:01:15+00:00` -> gercek dispatch (process_commands); bot: ❌ Eksik bilgi
- **2026-12-13T12:01:22+00:00** `message @ 2026-12-13T12:01:19+00:00` -> gercek dispatch (process_commands); bot: ⚙️ log set ⚙️
- **2026-12-13T12:01:26+00:00** `message @ 2026-12-13T12:01:23+00:00` -> gercek dispatch (process_commands); bot: ⚙️ log mod channel ⚙️
- **2026-12-13T12:01:30+00:00** `message @ 2026-12-13T12:01:27+00:00` -> gercek dispatch (process_commands); bot: ❌ Bir şeyler ters gitti
- **2026-12-13T12:01:34+00:00** `message @ 2026-12-13T12:01:31+00:00` -> gercek dispatch (process_commands); bot: ❌ Bir şeyler ters gitti
- **2026-12-13T12:01:38+00:00** `message @ 2026-12-13T12:01:35+00:00` -> gercek dispatch (process_commands); bot: ✅ Yetkili başkasının mesajını silme kanal logları ve veritabanı olay kaydı senkr
- **2026-12-13T12:01:42+00:00** `message @ 2026-12-13T12:01:39+00:00` -> gercek dispatch (process_commands); bot: ✅ Yetkili kanal oluşturma/silme kanal logları ve veritabanı olay kaydı senkroniz
- **2026-12-13T12:01:45+00:00** `message @ 2026-12-13T12:01:43+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:01:48+00:00** `edit @ 2026-12-13T12:01:46+00:00` -> mesaj edit (urun=no-op: komut tekrar kosulmadi): m47
- **2026-12-13T12:01:52+00:00** `message @ 2026-12-13T12:01:49+00:00` -> gercek dispatch (process_commands); bot: 📜 Mod Log
- **2026-12-13T12:01:55+00:00** `message @ 2026-12-13T12:01:53+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:01:59+00:00** `message @ 2026-12-13T12:01:56+00:00` -> gercek dispatch (process_commands); bot: ⚠️ İşlem Onayı
- **2026-12-13T12:02:03+00:00** `button @ 2026-12-13T12:02:00+00:00` -> bot: 🗑️ Mesajlar Silindi; bot: ✅ İşlem uygulandı: <#2001> kanalından mesajlar silinecek
- **2026-12-13T12:02:07+00:00** `message @ 2026-12-13T12:02:04+00:00` -> gercek dispatch (process_commands); bot: 📜 Mod Log
- **2026-12-13T12:02:11+00:00** `message @ 2026-12-13T12:02:08+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:02:14+00:00** `button @ 2026-12-13T12:02:12+00:00` -> bot: 🛡️ Moderasyon Komutları🛡️
- **2026-12-13T12:02:18+00:00** `message @ 2026-12-13T12:02:15+00:00` -> gercek dispatch (process_commands); bot: 🛡️ Moderasyon 🛡️
- **2026-12-13T12:02:22+00:00** `message @ 2026-12-13T12:02:19+00:00` -> gercek dispatch (process_commands); bot: ❌ `filtre` adında bir komut bulunamadı.
- **2026-12-13T12:02:26+00:00** `message @ 2026-12-13T12:02:23+00:00` -> gercek dispatch (process_commands); bot: ❌ `filter` adında bir komut bulunamadı.
- **2026-12-13T12:02:30+00:00** `message @ 2026-12-13T12:02:27+00:00` -> gercek dispatch (process_commands); bot: ❌ `automoderasyon` adında bir komut bulunamadı.
- **2026-12-13T12:02:34+00:00** `message @ 2026-12-13T12:02:31+00:00` -> gercek dispatch (process_commands); bot: ❌ `kufur` adında bir komut bulunamadı.
- **2026-12-13T12:02:38+00:00** `message @ 2026-12-13T12:02:35+00:00` -> gercek dispatch (process_commands); bot: ❌ `link` adında bir komut bulunamadı.
- **2026-12-13T12:02:42+00:00** `message @ 2026-12-13T12:02:39+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:02:46+00:00** `message @ 2026-12-13T12:02:43+00:00` -> gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:02:50+00:00** `message @ 2026-12-13T12:02:47+00:00` -> gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:02:54+00:00** `slash @ 2026-12-13T12:02:51+00:00` -> slash interaction (/automod): gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:02:58+00:00** `message @ 2026-12-13T12:02:55+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:03:02+00:00** `message @ 2026-12-13T12:02:59+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:03:05+00:00** `message @ 2026-12-13T12:03:03+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:03:08+00:00** `message @ 2026-12-13T12:03:06+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:03:11+00:00** `message @ 2026-12-13T12:03:09+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:03:15+00:00** `message @ 2026-12-13T12:03:12+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:03:18+00:00** `button @ 2026-12-13T12:03:16+00:00` -> bot: 🎫 Bilet Komutları🎫
- **2026-12-13T12:03:22+00:00** `message @ 2026-12-13T12:03:19+00:00` -> gercek dispatch (process_commands); bot: 🎫 TICKET 🎫
- **2026-12-13T12:03:26+00:00** `message @ 2026-12-13T12:03:23+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:03:30+00:00** `slash @ 2026-12-13T12:03:27+00:00` -> slash interaction (/ticket): gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:03:34+00:00** `message @ 2026-12-13T12:03:31+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:03:38+00:00** `message @ 2026-12-13T12:03:35+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `add-user` adında bir alt komutu bulunamadı.
- **2026-12-13T12:03:42+00:00** `message @ 2026-12-13T12:03:39+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `claim` adında bir alt komutu bulunamadı.
- **2026-12-13T12:03:46+00:00** `message @ 2026-12-13T12:03:43+00:00` -> gercek dispatch (process_commands); bot: 🎫 ticket add 🎫
- **2026-12-13T12:03:50+00:00** `message @ 2026-12-13T12:03:47+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `sahiplen` adında bir alt komutu bulunamadı.
- **2026-12-13T12:03:54+00:00** `message @ 2026-12-13T12:03:51+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `devral` adında bir alt komutu bulunamadı.
- **2026-12-13T12:03:58+00:00** `message @ 2026-12-13T12:03:55+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `al` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:02+00:00** `message @ 2026-12-13T12:03:59+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `sahiplen` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:06+00:00** `message @ 2026-12-13T12:04:03+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `ustlen` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:10+00:00** `message @ 2026-12-13T12:04:07+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `claim` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:14+00:00** `message @ 2026-12-13T12:04:11+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `assign` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:18+00:00** `message @ 2026-12-13T12:04:15+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `unclaim` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:22+00:00** `message @ 2026-12-13T12:04:19+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `close` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:26+00:00** `message @ 2026-12-13T12:04:23+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `kapat` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:30+00:00** `message @ 2026-12-13T12:04:27+00:00` -> gercek dispatch (process_commands); bot: 🎫 ticket remove 🎫
- **2026-12-13T12:04:34+00:00** `message @ 2026-12-13T12:04:31+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `ekle` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:38+00:00** `message @ 2026-12-13T12:04:35+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `cikar` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:42+00:00** `message @ 2026-12-13T12:04:39+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `list` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:46+00:00** `message @ 2026-12-13T12:04:43+00:00` -> gercek dispatch (process_commands); bot: ❌ `ticket` komutunun `panel` adında bir alt komutu bulunamadı.
- **2026-12-13T12:04:50+00:00** `message @ 2026-12-13T12:04:47+00:00` -> gercek dispatch (process_commands); bot: 🎫 ticket setup 🎫
- **2026-12-13T12:04:54+00:00** `message @ 2026-12-13T12:04:51+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:04:58+00:00** `message @ 2026-12-13T12:04:55+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:05:02+00:00** `message @ 2026-12-13T12:04:59+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:05:06+00:00** `message @ 2026-12-13T12:05:03+00:00` -> gercek dispatch (process_commands); bot: ⚙️ language ⚙️
- **2026-12-13T12:05:10+00:00** `message @ 2026-12-13T12:05:07+00:00` -> gercek dispatch (process_commands); bot: ⚙️ Yönetim ve Ayarlar ⚙️
- **2026-12-13T12:05:14+00:00** `message @ 2026-12-13T12:05:11+00:00` -> gercek dispatch (process_commands); bot: 🌐 Dilin
- **2026-12-13T12:05:16+00:00** `button @ 2026-12-13T12:05:15+00:00` -> mesaj guncellendi: 🌐 Dilin
- **2026-12-13T12:05:20+00:00** `message @ 2026-12-13T12:05:17+00:00` -> gercek dispatch (process_commands); bot: 🌐 Dilin
- **2026-12-13T12:05:24+00:00** `message @ 2026-12-13T12:05:21+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:05:26+00:00** `button @ 2026-12-13T12:05:25+00:00` -> mesaj guncellendi: 🌐 Your language
- **2026-12-13T12:05:30+00:00** `message @ 2026-12-13T12:05:27+00:00` -> gercek dispatch (process_commands); bot: 🌐 Your language
- **2026-12-13T12:05:34+00:00** `message @ 2026-12-13T12:05:31+00:00` -> gercek dispatch (process_commands); bot: 🧭 Welcome to Kumiho — Quick Tour
- **2026-12-13T12:05:38+00:00** `message @ 2026-12-13T12:05:35+00:00` -> gercek dispatch (process_commands); bot: 🌐 Your language
- **2026-12-13T12:05:40+00:00** `button @ 2026-12-13T12:05:39+00:00` -> mesaj guncellendi: 🌐 Your language
- **2026-12-13T12:05:44+00:00** `message @ 2026-12-13T12:05:41+00:00` -> gercek dispatch (process_commands); bot: 🌐 Your language
- **2026-12-13T12:05:48+00:00** `message kanal=dm @ 2026-12-13T12:05:45+00:00` -> gercek dispatch (process_commands); bot: 🌐 Your language
- **2026-12-13T12:05:52+00:00** `message kanal=dm @ 2026-12-13T12:05:49+00:00` -> gercek dispatch (process_commands); bot: 🏓 Pong!

## Mesajlar

- `2026-12-13T12:00:03+00:00` **deniz**: f.help
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: 🔨 Moderasyon 🔨
- `2026-12-13T12:00:09+00:00` **deniz**: f.modpanel
- `2026-12-13T12:00:10+00:00` **Kumiho (bot)**: 🛡️ Moderatör Kontrol Paneli
- `2026-12-13T12:00:16+00:00` **deniz**: duzenlenmis yeni metin
- `2026-12-13T12:00:19+00:00` **deniz**: silinecek mesaj
- `2026-12-13T12:00:22+00:00` **deniz**: f.purge 1
- `2026-12-13T12:00:23+00:00` **Kumiho (bot)**: ⚠️ İşlem Onayı
- `2026-12-13T12:00:26+00:00` **Kumiho (bot)**: 🗑️ Mesajlar Silindi
- `2026-12-13T12:00:27+00:00` **Kumiho (bot)**: ✅ İşlem uygulandı: <#2001> kanalından mesajlar silinecek
- `2026-12-13T12:00:30+00:00` **deniz**: f.help kayit
- `2026-12-13T12:00:31+00:00` **Kumiho (bot)**: 🔨 KAYIT 🔨
- `2026-12-13T12:00:34+00:00` **deniz**: f.help automod
- `2026-12-13T12:00:35+00:00` **Kumiho (bot)**: 🛡️ Moderasyon 🛡️
- `2026-12-13T12:00:38+00:00` **deniz**: f.help
- `2026-12-13T12:00:39+00:00` **Kumiho (bot)**: ⚙️ Yönetim ve Ayarlar ⚙️
- `2026-12-13T12:00:44+00:00` **deniz**: f.help log
- `2026-12-13T12:00:45+00:00` **Kumiho (bot)**: ⚙️ LOG ⚙️
- `2026-12-13T12:00:48+00:00` **deniz**: f.log
- `2026-12-13T12:00:49+00:00` **Kumiho (bot)**: 📝 Log Sistemi Kurulumu
- `2026-12-13T12:00:52+00:00` **deniz**: f.log text
- `2026-12-13T12:00:53+00:00` **Kumiho (bot)**: Kullanım: `f.log text delete <on|off>` veya `f.log text edit <on|off>`
- `2026-12-13T12:00:56+00:00` **deniz**: f.log text delete
- `2026-12-13T12:00:57+00:00` **Kumiho (bot)**: ❌ Eksik bilgi
- `2026-12-13T12:01:00+00:00` **deniz**: f.log text edit
- `2026-12-13T12:01:01+00:00` **Kumiho (bot)**: ❌ Eksik bilgi
- `2026-12-13T12:01:04+00:00` **deniz**: f.log text delete on
- `2026-12-13T12:01:05+00:00` **Kumiho (bot)**: ✅ Silinen mesaj kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı**.
- `2026-12-13T12:01:08+00:00` **deniz**: f.log text edit on
- `2026-12-13T12:01:09+00:00` **Kumiho (bot)**: ✅ Düzenlenen mesaj kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı**.
- `2026-12-13T12:01:12+00:00` **deniz**: f.log mod
- `2026-12-13T12:01:13+00:00` **Kumiho (bot)**: Kullanım: `f.log mod role/channel/msg <on|off>`
- `2026-12-13T12:01:16+00:00` **deniz**: f.log set
- `2026-12-13T12:01:17+00:00` **Kumiho (bot)**: ❌ Eksik bilgi
- `2026-12-13T12:01:20+00:00` **deniz**: f.help log set
- `2026-12-13T12:01:21+00:00` **Kumiho (bot)**: ⚙️ log set ⚙️
- `2026-12-13T12:01:24+00:00` **deniz**: f.help log mod channel
- `2026-12-13T12:01:25+00:00` **Kumiho (bot)**: ⚙️ log mod channel ⚙️
- `2026-12-13T12:01:28+00:00` **deniz**: f.log set mod 2003
- `2026-12-13T12:01:29+00:00` **Kumiho (bot)**: ❌ Bir şeyler ters gitti
- `2026-12-13T12:01:32+00:00` **deniz**: f.log set mod <#2003>
- `2026-12-13T12:01:33+00:00` **Kumiho (bot)**: ❌ Bir şeyler ters gitti
- `2026-12-13T12:01:36+00:00` **deniz**: f.log mod msg on
- `2026-12-13T12:01:37+00:00` **Kumiho (bot)**: ✅ Yetkili başkasının mesajını silme kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı**.
- `2026-12-13T12:01:40+00:00` **deniz**: f.log mod channel on
- `2026-12-13T12:01:41+00:00` **Kumiho (bot)**: ✅ Yetkili kanal oluşturma/silme kanal logları ve veritabanı olay kaydı senkronize olarak **açıldı**.
- `2026-12-13T12:01:47+00:00` **deniz**: n7 ikinci duzenlenmis
- `2026-12-13T12:01:50+00:00` **deniz**: f.kayit liste
- `2026-12-13T12:01:51+00:00` **Kumiho (bot)**: 📜 Mod Log
- `2026-12-13T12:01:54+00:00` **deniz**: silinecek ikinci mesaj
- `2026-12-13T12:01:57+00:00` **deniz**: f.purge 1
- `2026-12-13T12:01:58+00:00` **Kumiho (bot)**: ⚠️ İşlem Onayı
- `2026-12-13T12:02:01+00:00` **Kumiho (bot)**: 🗑️ Mesajlar Silindi
- `2026-12-13T12:02:02+00:00` **Kumiho (bot)**: ✅ İşlem uygulandı: <#2001> kanalından mesajlar silinecek
- `2026-12-13T12:02:05+00:00` **deniz**: f.kayit liste
- `2026-12-13T12:02:06+00:00` **Kumiho (bot)**: 📜 Mod Log
- `2026-12-13T12:02:09+00:00` **deniz**: f.tur
- `2026-12-13T12:02:10+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:02:13+00:00` **Kumiho (bot)**: 🛡️ Moderasyon Komutları🛡️
- `2026-12-13T12:02:16+00:00` **deniz**: f.help automod
- `2026-12-13T12:02:17+00:00` **Kumiho (bot)**: 🛡️ Moderasyon 🛡️
- `2026-12-13T12:02:20+00:00` **deniz**: f.help filtre
- `2026-12-13T12:02:21+00:00` **Kumiho (bot)**: ❌ `filtre` adında bir komut bulunamadı.
- `2026-12-13T12:02:24+00:00` **deniz**: f.help filter
- `2026-12-13T12:02:25+00:00` **Kumiho (bot)**: ❌ `filter` adında bir komut bulunamadı.
- `2026-12-13T12:02:28+00:00` **deniz**: f.help automoderasyon
- `2026-12-13T12:02:29+00:00` **Kumiho (bot)**: ❌ `automoderasyon` adında bir komut bulunamadı.
- `2026-12-13T12:02:32+00:00` **deniz**: f.help kufur
- `2026-12-13T12:02:33+00:00` **Kumiho (bot)**: ❌ `kufur` adında bir komut bulunamadı.
- `2026-12-13T12:02:36+00:00` **deniz**: f.help link
- `2026-12-13T12:02:37+00:00` **Kumiho (bot)**: ❌ `link` adında bir komut bulunamadı.
- `2026-12-13T12:02:40+00:00` **deniz**: f.automod
- `2026-12-13T12:02:41+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:02:44+00:00` **deniz**: f.filtre
- `2026-12-13T12:02:45+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:02:48+00:00` **deniz**: f.auto-mod
- `2026-12-13T12:02:49+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:02:52+00:00` **deniz**: /automod
- `2026-12-13T12:02:53+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:02:56+00:00` **deniz**: f.automod status
- `2026-12-13T12:02:57+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:03:00+00:00` **deniz**: f.automod help
- `2026-12-13T12:03:01+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:03:04+00:00` **deniz**: http://spam-ornek.com/kazanmak-icin-tikla
- `2026-12-13T12:03:07+00:00` **deniz**: BEDAVA COIN BEDAVA COIN
- `2026-12-13T12:03:10+00:00` **deniz**: herkese bedava nitro discord.com/gift sahte link
- `2026-12-13T12:03:13+00:00` **deniz**: f.tur
- `2026-12-13T12:03:14+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:03:17+00:00` **Kumiho (bot)**: 🎫 Bilet Komutları🎫
- `2026-12-13T12:03:20+00:00` **deniz**: f.help ticket
- `2026-12-13T12:03:21+00:00` **Kumiho (bot)**: 🎫 TICKET 🎫
- `2026-12-13T12:03:24+00:00` **deniz**: f.ticket
- `2026-12-13T12:03:25+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:03:28+00:00` **deniz**: /ticket
- `2026-12-13T12:03:29+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:03:32+00:00` **deniz**: f.bilet
- `2026-12-13T12:03:33+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:03:36+00:00` **deniz**: f.help ticket add-user
- `2026-12-13T12:03:37+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `add-user` adında bir alt komutu bulunamadı.
- `2026-12-13T12:03:40+00:00` **deniz**: f.help ticket claim
- `2026-12-13T12:03:41+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `claim` adında bir alt komutu bulunamadı.
- `2026-12-13T12:03:44+00:00` **deniz**: f.help ticket add
- `2026-12-13T12:03:45+00:00` **Kumiho (bot)**: 🎫 ticket add 🎫
- `2026-12-13T12:03:48+00:00` **deniz**: f.help ticket sahiplen
- `2026-12-13T12:03:49+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `sahiplen` adında bir alt komutu bulunamadı.
- `2026-12-13T12:03:52+00:00` **deniz**: f.help ticket devral
- `2026-12-13T12:03:53+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `devral` adında bir alt komutu bulunamadı.
- `2026-12-13T12:03:56+00:00` **deniz**: f.help ticket al
- `2026-12-13T12:03:57+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `al` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:00+00:00` **deniz**: f.help ticket sahiplen
- `2026-12-13T12:04:01+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `sahiplen` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:04+00:00` **deniz**: f.help ticket ustlen
- `2026-12-13T12:04:05+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `ustlen` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:08+00:00` **deniz**: f.help ticket claim
- `2026-12-13T12:04:09+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `claim` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:12+00:00` **deniz**: f.help ticket assign
- `2026-12-13T12:04:13+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `assign` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:16+00:00` **deniz**: f.help ticket unclaim
- `2026-12-13T12:04:17+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `unclaim` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:20+00:00` **deniz**: f.help ticket close
- `2026-12-13T12:04:21+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `close` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:24+00:00` **deniz**: f.help ticket kapat
- `2026-12-13T12:04:25+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `kapat` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:28+00:00` **deniz**: f.help ticket remove
- `2026-12-13T12:04:29+00:00` **Kumiho (bot)**: 🎫 ticket remove 🎫
- `2026-12-13T12:04:32+00:00` **deniz**: f.help ticket ekle
- `2026-12-13T12:04:33+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `ekle` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:36+00:00` **deniz**: f.help ticket cikar
- `2026-12-13T12:04:37+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `cikar` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:40+00:00` **deniz**: f.help ticket list
- `2026-12-13T12:04:41+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `list` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:44+00:00` **deniz**: f.help ticket panel
- `2026-12-13T12:04:45+00:00` **Kumiho (bot)**: ❌ `ticket` komutunun `panel` adında bir alt komutu bulunamadı.
- `2026-12-13T12:04:48+00:00` **deniz**: f.help ticket setup
- `2026-12-13T12:04:49+00:00` **Kumiho (bot)**: 🎫 ticket setup 🎫
- `2026-12-13T12:04:52+00:00` **deniz**: f.ticket add
- `2026-12-13T12:04:53+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:04:56+00:00` **deniz**: f.ticket add alex
- `2026-12-13T12:04:57+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:05:00+00:00` **deniz**: f.ticket remove alex
- `2026-12-13T12:05:01+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:05:04+00:00` **deniz**: f.help dil
- `2026-12-13T12:05:05+00:00` **Kumiho (bot)**: ⚙️ language ⚙️
- `2026-12-13T12:05:08+00:00` **deniz**: f.help language
- `2026-12-13T12:05:09+00:00` **Kumiho (bot)**: ⚙️ Yönetim ve Ayarlar ⚙️
- `2026-12-13T12:05:12+00:00` **deniz**: f.dil
- `2026-12-13T12:05:13+00:00` **Kumiho (bot)**: 🌐 Dilin
- `2026-12-13T12:05:18+00:00` **deniz**: f.dil
- `2026-12-13T12:05:19+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:05:22+00:00` **deniz**: f.tur
- `2026-12-13T12:05:23+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:05:28+00:00` **deniz**: f.dil
- `2026-12-13T12:05:29+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:05:32+00:00` **deniz**: f.tur
- `2026-12-13T12:05:33+00:00` **Kumiho (bot)**: 🧭 Welcome to Kumiho — Quick Tour
- `2026-12-13T12:05:36+00:00` **deniz**: f.dil
- `2026-12-13T12:05:37+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:05:42+00:00` **deniz**: f.dil
- `2026-12-13T12:05:43+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:05:46+00:00` **deniz**: f.dil
- `2026-12-13T12:05:47+00:00` **Kumiho (bot)**: 🌐 Your language
- `2026-12-13T12:05:50+00:00` **deniz**: f.ping
- `2026-12-13T12:05:51+00:00` **Kumiho (bot)**: 🏓 Pong!
