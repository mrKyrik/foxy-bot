# EMU-GAP-P3 Report — GAP features blind measurement (moderator persona)

- Sessions: TBD (see walkthrough)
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

TBD

## Scenario 4 — Edit/delete message logs

TBD

## Overall scoreboard

TBD

## Top 5 frictions

TBD
