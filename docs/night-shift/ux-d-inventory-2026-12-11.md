# UX-D Inventory — Commands Still Requiring Text Input (2026-12-11)

Card: t_70768248 · Method: AST scan (`@commands.command/hybrid/group` + `@app_commands.command`, listeners excluded) + `wait_for` scan. This report is the baseline (before) measurement.

## 1. Numbers (before)

- Total command nodes: **299**
- With a mandatory text argument required by the signature: **90**
- Hybrid (Discord selector in slash, text in prefix): **78**
- Slash only: **43** · Prefix only: **178**
- `bot.wait_for("message", ...)` points: **5** (economy 3, fun 2 — §4)

| File | Nodes | Mandatory text |
|---|---:|---:|
| `Commands/administration/db_settings.py` | 34 | 23 |
| `Commands/administration/moderation.py` | 22 | 11 |
| `Commands/administration/permissions.py` | 8 | 6 |
| `Commands/administration/settings.py` | 34 | 24 |
| `Commands/administration/setup.py` | 1 | 0 |
| `Commands/automod.py` | 8 | 0 |
| `Commands/economy.py` | 36 | 0 |
| `Commands/forms.py` | 4 | 3 |
| `Commands/forums.py` | 7 | 6 |
| `Commands/fun.py` | 78 | 9 |
| `Commands/giveaways.py` | 5 | 0 |
| `Commands/leveling.py` | 22 | 7 |
| `Commands/nsfw.py` | 9 | 0 |
| `Commands/owner.py` | 7 | 0 |
| `Commands/private_voice.py` | 1 | 0 |
| `Commands/role_sync.py` | 1 | 0 |
| `Commands/suggestions.py` | 6 | 1 |
| `Commands/tickets.py` | 4 | 0 |
| `Commands/utils.py` | 12 | 0 |

Nuance: the economy `buy/sell/use/pay/deposit/withdraw` arguments are optional in the signature (`=None`) but mandatory in practice; an empty call returns an error embed (see §2 separately).

## 2. Target areas

### Economy — PANEL WILL BE IMPLEMENTED
- `buy <esya>`: in prefix the ID is typed → **f.econpanel: shop Select → confirmation → buy helper**.
- `sell <esya> [adet]`: → **panel: inventory Select → amount modal → confirmation**.
- `use/pay/deposit/withdraw`: modal/selection candidate; deferred in this slice (helper risk).
- `wait_for` games (blackjack/highlow/marry): out of scope.

### Ticket — PANEL WILL BE IMPLEMENTED (added to the existing pattern)
- Opening with button+modal, closing with confirmation, claiming with a button (already done).
- Missing `ticket add/remove <üye>` → **Add/Remove buttons on TicketCloseView → UserSelect → confirmation**.

### Fun — PANEL WILL BE IMPLEMENTED
- Reaction commands: the action name is typed (`f.hug @x`) → **f.funpanel: action Select + UserSelect + Apply** (existing callbacks).
- `8ball <soru>` → modal button; `coinflip` no-argument button.
- `trivia` wait_for letter game: left as is.

### Remaining areas — inventory (deferred with rationale)
- `settings.py`+`db_settings.py` (47 toggles): `f.setup` dropdowns write to the same DB; a second panel is a conflict surface → candidate: `f.logpanel`.
- `moderation.py` (11): the modpanel + hybrid with selection covers it; the `warn/clearwarn` modal is next work.
- `permissions.py` (6): command name Select/autocomplete candidate.
- `leveling.py` (7): rankpanel exists; the rest is within the setup dropdown scope.
- `forums/forms/suggestions`: modal/question-Select flows exist; `suggest approve/deny <id>` ID-Select candidate.
- `giveaways`: duration/reward modal candidate. `utils/owner/private_voice/role_sync/automod/nsfw`: little text obligation.

## 3. Pattern decisions (impact analysis)

- New entries are **prefix-only** (`f.econpanel`, `f.funpanel`): 100 global slash limit (FINAL-3 lesson); hybrid node count/test contracts are not broken.
- Owner check `interaction_check`; in the modal-opening step check→`send_modal`; in the others the first line is `defer(ephemeral=True)`.
- Economy buy/sell SQL is from a common helper shared by command and panel; command embed texts stay the same.
- Ticket add/remove permission logic is a single helper; command + panel use the same path.
- The Fun panel calls the existing callbacks with a real prefix ctx (FunMemberSelectView pattern).

## 4. wait_for points

- `Commands/economy.py:1703` — blackjack
- `Commands/economy.py:1831` — highlow
- `Commands/economy.py:2219` — marry
- `Commands/fun.py:771` — trivia
- `Commands/fun.py:1705` — slash trivia

## 5. Full list — those whose signature requires text

- `Commands/administration/db_settings.py:146` `db_text_delete` — state
- `Commands/administration/db_settings.py:150` `db_text_edit` — state
- `Commands/administration/db_settings.py:159` `db_voice_join` — state
- `Commands/administration/db_settings.py:163` `db_voice_switch` — state
- `Commands/administration/db_settings.py:167` `db_voice_stream` — state
- `Commands/administration/db_settings.py:176` `db_mod_role` — state
- `Commands/administration/db_settings.py:180` `db_mod_channel` — state
- `Commands/administration/db_settings.py:184` `db_mod_msg` — state
- `Commands/administration/db_settings.py:193` `db_server_update` — state
- `Commands/administration/db_settings.py:197` `db_server_emoji` — state
- `Commands/administration/db_settings.py:201` `db_server_role` — state
- `Commands/administration/db_settings.py:205` `db_server_perm` — state
- `Commands/administration/db_settings.py:214` `db_warn_add` — state
- `Commands/administration/db_settings.py:218` `db_warn_remove` — state
- `Commands/administration/db_settings.py:227` `db_ticket_create` — state
- `Commands/administration/db_settings.py:231` `db_ticket_close` — state
- `Commands/administration/db_settings.py:240` `db_app_create` — state
- `Commands/administration/db_settings.py:244` `db_app_accept` — state
- `Commands/administration/db_settings.py:248` `db_app_reject` — state
- `Commands/administration/db_settings.py:257` `db_invite_create` — state
- `Commands/administration/db_settings.py:261` `db_invite_use` — state
- `Commands/administration/db_settings.py:270` `db_role_add` — state
- `Commands/administration/db_settings.py:274` `db_role_remove` — state
- `Commands/administration/moderation.py:301` `unban` — user_id
- `Commands/administration/moderation.py:706` `warn` — user
- `Commands/administration/moderation.py:835` `clearwarn` — warn_id
- `Commands/administration/moderation.py:884` `vmute` — user
- `Commands/administration/moderation.py:929` `vunmute` — user
- `Commands/administration/moderation.py:973` `vdeafen` — user
- `Commands/administration/moderation.py:1018` `vundeafen` — user
- `Commands/administration/moderation.py:1062` `vdisconnect` — user
- `Commands/administration/moderation.py:1114` `vmove` — user, channel
- `Commands/administration/moderation.py:1184` `create_channel` — channel_name
- `Commands/administration/moderation.py:1209` `delete_channel` — channel
- `Commands/administration/permissions.py:31` `yetki_ekle` — komut_adi, rol
- `Commands/administration/permissions.py:71` `yetki_kaldir` — komut_adi, rol
- `Commands/administration/permissions.py:128` `komut_kapat` — komut_adi
- `Commands/administration/permissions.py:151` `komut_ac` — komut_adi
- `Commands/administration/permissions.py:183` `panel_yetki_ekle` — hedef, seviye
- `Commands/administration/permissions.py:205` `panel_yetki_sil` — hedef
- `Commands/administration/settings.py:39` `log_set` — log_type, channel
- `Commands/administration/settings.py:84` `log_text_delete` — state
- `Commands/administration/settings.py:88` `log_text_edit` — state
- `Commands/administration/settings.py:97` `log_voice_join` — state
- `Commands/administration/settings.py:101` `log_voice_switch` — state
- `Commands/administration/settings.py:105` `log_voice_stream` — state
- `Commands/administration/settings.py:114` `log_mod_role` — state
- `Commands/administration/settings.py:118` `log_mod_channel` — state
- `Commands/administration/settings.py:122` `log_mod_msg` — state
- `Commands/administration/settings.py:131` `log_server_update` — state
- `Commands/administration/settings.py:135` `log_server_emoji` — state
- `Commands/administration/settings.py:139` `log_server_role` — state
- `Commands/administration/settings.py:143` `log_server_perm` — state
- `Commands/administration/settings.py:152` `log_warn_add` — state
- `Commands/administration/settings.py:156` `log_warn_remove` — state
- `Commands/administration/settings.py:165` `log_ticket_create` — state
- `Commands/administration/settings.py:169` `log_ticket_close` — state
- `Commands/administration/settings.py:178` `log_app_create` — state
- `Commands/administration/settings.py:182` `log_app_accept` — state
- `Commands/administration/settings.py:186` `log_app_reject` — state
- `Commands/administration/settings.py:195` `log_invite_create` — state
- `Commands/administration/settings.py:199` `log_invite_use` — state
- `Commands/administration/settings.py:208` `log_role_add` — state
- `Commands/administration/settings.py:212` `log_role_remove` — state
- `Commands/forms.py:706` `form_olustur` — form_id, baslik, form_turu, soru_1
- `Commands/forms.py:827` `form_sil` — form_id
- `Commands/forms.py:857` `form_mesaji_gonder` — form_id
- `Commands/forums.py:173` `forum_olustur_sub` — isim
- `Commands/forums.py:187` `forum_mesaj_sub` — forum, baslik, icerik
- `Commands/forums.py:204` `forum_sil_sub` — forum
- `Commands/forums.py:220` `forum_olustur` — isim
- `Commands/forums.py:234` `forum_mesaj` — forum, baslik, icerik
- `Commands/forums.py:248` `forum_sil` — forum
- `Commands/fun.py:1083` `slash_8ball` — soru
- `Commands/fun.py:1098` `slash_say` — mesaj
- `Commands/fun.py:1174` `slash_mock` — mesaj
- `Commands/fun.py:1184` `slash_love` — uye
- `Commands/fun.py:1250` `slash_rage_ver` — uye
- `Commands/fun.py:1313` `slash_rage_remove` — uye, miktar
- `Commands/fun.py:1353` `slash_rage_set` — uye, miktar
- `Commands/fun.py:1574` `slash_rps` — secim
- `Commands/fun.py:1602` `slash_choose` — secenekler
- `Commands/leveling.py:928` `level_multiplier_add` — role, multiplier
- `Commands/leveling.py:955` `level_multiplier_remove` — role
- `Commands/leveling.py:1062` `level_channel_set` — channel
- `Commands/leveling.py:1113` `level_xp_rate_set` — min_xp, max_xp
- `Commands/leveling.py:1178` `level_rank_color` — hex_code
- `Commands/leveling.py:1268` `addxp_cmd` — member, amount
- `Commands/leveling.py:1292` `removexp_cmd` — member, amount
- `Commands/suggestions.py:114` `suggest_gonder` — metin


## 6. After — impact analysis (2026-12-12)

| Panel | Entry | Covered old command | Flow |
|---|---|---|---|
| Economy | `f.econpanel` | `buy`, `sell` (+ balance/inventory viewing) | Shop Select→confirmation; inventory Select→amount modal→confirmation |
| Ticket | Existing ticket message | `ticket add`, `ticket remove` | 👤 button→UserSelect→confirmation (permission re-checked at the moment of confirmation) |
| Fun | `f.funpanel` | 18 reactions (`hug`…`dance`, `slap`), `8ball`, `roll`, `coinflip` | Action Select+UserSelect→Apply; question/face modal |

- Text-free reachable command surface: **25** (2 economy + 2 ticket + 21 fun). The old text paths remained backward compatible (no breakage); the count of 90 nodes with a mandatory signature therefore did not change — the gain is at the new entry points.
- New hybrid nodes: **0** (100 global slash limit preserved; `econpanel`/`funpanel` prefix-only). No registry/sync impact.
- Shared helper refactors: economy `execute_buy/execute_sell`, ticket `_ticket_owner/_can_manage_ticket` — command and panel use the same SQL/permission path, embed texts preserved.
- Deferred items remain with the same rationale as in §2 (settings/db toggles within the setup dropdown scope; permissions/forums/forms/giveaways modal/Select candidates).
- Tests: `tests/test_econ_panel_ux.py` (13), `tests/test_ticket_panel_ux.py` (9), `tests/test_fun_panel_ux.py` (10) + contract test updates (`test_slash_economy`, `test_slash_eglence`).
