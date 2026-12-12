# SLASH DÜZELTME-1 Raporu (K-01..K-04)

Kaynak: `docs/slash-migration/test-raporu.md` (t_0563a0cd, kod tabanı f036a0e).
Bu tur: kod tabanı güncel dal HEAD'i (`b97a827` sonrası); bulgular tek tek yeniden doğrulandı.
Push/deploy/SSH yapılmadı.

## Değişen dosyalar

| Dosya | Değişiklik |
|---|---|
| `main.py` | K-01: `AUTO_SYNC_SLASH_COMMANDS` ortam anahtarı + `on_ready` içinde global `bot.tree.sync()` (hata `log.exception` ile loglanır). K-04: tree error handler'ın "diğer hatalar" dalına log + genel ephemeral Türkçe mesaj eklendi; bozuk `exc_info=error` kullanımı `(type(error), error, error.__traceback__)` ile düzeltildi. |
| `Commands/owner.py` | K-02: `f.sync` komutuna `@commands.is_owner()` eklendi. |
| `Commands/administration/permissions.py` | K-03: 8 app komutunda `@kumiho_check("owner")` → `@kumiho_app_check("owner")`; kullanılmayan `kumiho_check` importu kaldırıldı. |
| `tests/test_slash_permissions.py` | Yeni: 6 test (5 statik + 1 runtime check listesi doğrulaması). |
| `docs/slash-migration/duzeltme-raporu.md` | Bu rapor. |

## K-01 — Otomatik tree sync yok → DÜZELDİ

- `main.py` ortam değişkenleri bölümüne `AUTO_SYNC_SLASH_COMMANDS` eklendi
  (varsayılan açık; `0`/`false`/`no`/`off`/boş ile kapatılabilir).
- İlk `on_ready`'de (`_ready_done` guard'ı sayesinde reconnect'lerde tekrarlanmaz):
  ```python
  if AUTO_SYNC_SLASH_COMMANDS:
      try:
          synced_commands = await bot.tree.sync()
          log.info("Global slash sync tamamlandı: %d komut.", len(synced_commands))
      except Exception:
          log.exception("Global slash sync başarısız oldu (K-01)")
  ```
- `f.sync` (guild-scoped, anında) manuel yol olarak aynen korundu.

## K-02 — f.sync yetkisiz → DÜZELDİ

- `Commands/owner.py:195` `sync_tree` üzerine `@commands.is_owner()` eklendi.
- Not: Owner cog'unda zaten `cog_check` (OWNER_ID env + `bot.is_owner`) tüm cog'u
  kapsıyordu; explicit dekoratör savunmada derinlik + statik doğrulanabilirlik için eklendi.
  Bot `owner_ids` ile kurulduğu için env sahipleri de `is_owner()`'dan geçmeye devam eder.

## K-03 — Slash yetki no-op → DÜZELDİ

- `permissions.py` içindeki 8 komut (`yetki ekle/kaldir/listele`, `komut-kapat`,
  `komut-ac`, `panel-yetki ekle/sil/listele`) artık `@kumiho_app_check("owner")`
  kullanıyor (`forms.py` deseniyle aynı). Böylece `app_commands.check` predicate'i
  `__discord_app_commands_checks__` altına yazılıyor ve `evaluate_kumiho_permissions`
  içindeki DB `command_permissions` (is_enabled / allowed_roles) kontrolü slash'ta fiilen çalışıyor.
- Runtime doğrulama: cog instance'ında 8/8 app komutunun `Command.checks` listesi dolu (1'er check).

## K-04 — on_app_command_error ölü kod → DÜZELDİ (kısmen önceden bağlıydı)

- Bu dalın HEAD'inde handler zaten `@bot.tree.error` ile bağlıydı (`@bot.event` hâli yoktu);
  eksik dal tamamlandı:
  - `CommandDisabled` / `CommandNotAllowed`: `❌ {hata}` ephemeral mesaj.
  - `app_commands.CheckFailure`: "Bu komutu kullanmak için yetkiniz yok." ephemeral mesaj.
  - Diğer hatalar: `log.error` (düzeltilmiş `exc_info` tuple'ı ile) + kullanıcıya genel
    ephemeral Türkçe mesaj; mesaj gönderilemezse `log.exception`.
  - `interaction.response.is_done()` kontrolü tüm dallarda korundu.

## Test sonuçları

```
$ python -m py_compile main.py Commands/owner.py Commands/administration/permissions.py tests/test_slash_permissions.py
PY_COMPILE_OK

$ python -m pytest tests/test_slash_permissions.py
6 passed

$ python -m pytest tests/ -q
165 passed, 7 skipped, 0 failed
```

Önceki baz (159 passed / 7 skipped) korundu; +6 yeni test eklendi.

## Kapanış durumu

| Bulgu | Durum |
|---|---|
| K-01 Otomatik tree sync | ✅ Düzeltildi |
| K-02 f.sync yetkisiz | ✅ Düzeltildi |
| K-03 Slash yetki no-op | ✅ Düzeltildi |
| K-04 on_app_command_error ölü kod | ✅ Düzeltildi (handler bağlıydı, genel-hata dalı + exc_info tamamlandı) |

Push/deploy/SSH yapılmadı; değişiklikler bu worktree dalında incelemeye hazır.
