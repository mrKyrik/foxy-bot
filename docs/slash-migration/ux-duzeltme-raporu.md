# Slash UX Fix Report (K-05..K-08)

Source: findings K-05..K-08 from `docs/slash-migration/test-raporu.md` (t_0563a0cd, commit 4ca17d9).
Scope: `Commands/forms.py`, `Commands/administration/permissions.py`. No push/deploy/SSH was done.

## K-05 — defer + followup (11 commands)

The first executed line of the 11 slash callbacks that touch the DB is now
`await interaction.response.defer(ephemeral=True)`; all result messages go via
`interaction.followup.send(...)` instead of `interaction.response.send_message(...)`:

- forms.py: `form_olustur`, `form_sil`, `form_mesaji_gonder`
- permissions.py: `yetki_ekle`, `yetki_kaldir`, `yetki_listele`, `komut_kapat`,
  `komut_ac`, `panel_yetki_ekle`, `panel_yetki_sil`, `panel_yetki_listele`

The original `ephemeral=True` flags on messages were preserved (no flag was added to success embeds
that used to be public). The autocomplete callback (`form_id_autocompletion`)
and modal-opening paths were not touched.

## K-06 — default_permissions (forms.py)

`@app_commands.default_permissions(administrator=True)` was added to the
`form_olustur`, `form_sil`, `form_mesaji_gonder` commands.
The runtime check (`@kumiho_app_check("owner")`) was kept as-is.

## K-07 — parameter descriptions (@app_commands.describe, 22/22)

Turkish descriptions of ≤100 characters were added to all parameters:

- `/form_olustur` (11): form_id, baslik, form_turu, soru_1..soru_5, hedef_kanal,
  hedef_roller, yayin_kanali. The `hedef_roller` description gives an example of the comma-separated role ID
  format (`123…,987…`).
- `yetki ekle` / `yetki kaldir` (komut_adi, rol), `komut-kapat` / `komut-ac` (komut_adi),
  `panel-yetki ekle` (hedef, seviye), `panel-yetki sil` (hedef),
  `form_sil` / `form_mesaji_gonder` (form_id).

## K-08 — embed standardization

The 4 commands that returned plain text were converted to standard embeds via `core/embed.EmbedBuilder`
(text contents preserved; error = red `❌ Hata`, success = green):

- `form_olustur`: success + 6 validation errors
- `form_sil`: not-found error + success
- `yetki ekle`: command-not-found error + success
- `yetki kaldir`: role-not-found error + success

Existing embeds and plain texts in the other commands (outside K-08's scope) were not changed.

## Verification

- `python -m py_compile Commands/forms.py Commands/administration/permissions.py` — OK
- AST audit (manual): in all 11 commands the first statement is `defer`, exactly 1 defer per command,
  no `response.send_message` remains; all 22 parameters have a describe (all ≤100 chars),
  `default_permissions(administrator=True)` present in the 3 form commands.
- `python -m pytest -q` — **159 passed, 7 skipped, 0 failed** (same as the pre-change baseline).
  `tests/test_discord_ux.py` and `tests/test_moderation_defer_order.py` passed within the full suite.

## Notes

- defer was placed on the first line, before the docstrings (consistent with the static "first line is defer" audit);
  docstring texts were preserved in the source.
- Behavior change is minimal: DB queries, validation order and Turkish texts are the same;
  only the timing of the first response (defer→followup), command visibility in the Discord UI, and
  the embed format changed.
