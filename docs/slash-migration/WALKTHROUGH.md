# Walkthrough — Slash Denetimi + Supervisor Kurulumu

Görev: `t_be62b373` · Dal: `night/slash-audit` · Tarih: 2026-12-11
Kod değişikliği **yok**; yalnızca denetim, rapor ve izleme düzeni.

## 1. Ne teslim edildi

| Dosya | Amaç |
|---|---|
| `docs/slash-migration/audit-raporu.md` | Bağımsız denetim; 15 madde, P0/P1/P2 öncelikli, satır kanıtlı |
| `docs/slash-migration/SUPERVISOR.md` | Durum dosyası; `<!-- SUPERVISOR:OTOMATIK:* -->` bloğu her çalışmada tazelenir |
| `docs/slash-migration/supervisor_check.py` | Salt-okunur denetleyici (AST + statik sinyaller) |
| `%LOCALAPPDATA%\hermes\scripts\kumiho_slash_supervisor.py` | Cron sarmalayıcısı (repo dışında, cron `--script` gereksinimi) |
| Cron job `kumiho-slash-supervisor` (`9ec01d014edd`) | Her 30 dk, `--no-agent` (LLM'e bağımlı değil) |

## 2. Denetimin özeti

Envanter: **11 slash komut** (5 tek + 6 alt komut, 2 grup) ve **150 prefix komut yüzeyi**
(109 üst düzey + 41 alt komut, 13 grup).

- **P0-1:** `permissions.py` içindeki 8 slash komut `@kumiho_check` (prefix check) kullanıyor;
  `discord.py` app komutları yalnız `__discord_app_commands_checks__` okuduğu için yetki
  kontrolü hiç çalışmıyor. `kumiho_app_check` import edilmiş ama kullanılmamış.
- **P0-2:** `main.py` açılışında `tree.sync()` yok; slash komutlar yalnız owner'ın `f.sync`
  komutuyla, o da guild-scope senkronlanıyor.
- **P1:** 11/11 komutta `defer` yok (özellikle `/form_mesaji_gonder` riskli), `guild_only` yok,
  `app_commands.describe` 0, izin anahtarı `interaction.command.name` (leaf) olduğu için
  `/yetki ekle` ile `/panel-yetki ekle` çakışıyor, genel hata yanıtsız.
- **P2:** embed/ephemeral tutarsızlığı, isim/docstring kuralı, grup izinleri, çift bakım,
  test/cooldown/l10n eksikleri.

Ayrıntı ve kanıt satırları: `docs/slash-migration/audit-raporu.md`.

## 3. Supervisor'u doğrulama (manuel)

```bash
# 1) Özet çıktı (kod değiştirmez, dosya yazmaz)
python docs/slash-migration/supervisor_check.py --repo .

# Beklenen (bu commit itibarıyla):
# [slash-supervisor] ... · slash 5 komut + 6 alt + 2 grup · prefix 109+41
# [slash-supervisor] denetim: 0/15 kapalı · açık bulgu 15 · P0: P0-1, P0-2 · P1: ...

# 2) Durum dosyasını güncelle
python docs/slash-migration/supervisor_check.py --repo . --update
sed -n '/SUPERVISOR:OTOMATIK:BASLANGIC/,/SUPERVISOR:OTOMATIK:BITIS/p' docs/slash-migration/SUPERVISOR.md

# 3) Makine-okunur çıktı
python docs/slash-migration/supervisor_check.py --repo . --json | head -40
```

Denetleyici yalnız şunları yazar: `SUPERVISOR.md` otomatik bloğu (dosya git'te takipli ise)
ve `~/.hermes/state/kumiho-slash-supervisor/state.json` (delta hesabı). Ağ erişimi yok.

## 4. Cron job doğrulama

```bash
hermes cron list | grep -A6 kumiho-slash-supervisor
hermes cron status
hermes cron runs 9ec01d014edd                 # son çalışmalar
hermes cron run 9ec01d014edd                  # hemen bir kez çalıştır
```

Job `--no-agent` modunda çalışır: LLM çağrısı yok, sağlayıcı/rate-limit sorunlarından
etkilenmez. Sarmalayıcı, denetleyiciyi önce çalışma ağacında arar; yoksa
`night/slash-audit` ref'inden `git show` ile geçici dosyaya alır — yani dal merge
edilmeden de çalışır. Repo dışına yazmaz (durum dosyası merge öncesi
`~/.hermes/state/.../SUPERVISOR.md` altına düşer).

## 5. İlerleme nasıl izlenir

`audit-raporu.md` içindeki her madde bir onay kutusudur:

```markdown
- [ ] P0-1 Slash komutlarda `@kumiho_check` ...   → açık
- [x] P0-1 ...                                    → kapalı
```

Supervisor her 30 dakikada kutuları sayar; `SUPERVISOR.md` bloğunda
`Denetim ilerlemesi: X/15 madde kapalı` ve açık ID listesi görünür. Bir düzeltme
yapıldığında kutu `[x]` yapılmalı ve ilgili statik sinyal de düzelmelidir
(ör. P0-1 için `kumiho_check` → `kumiho_app_check`), aksi halde bulgu açık kalır.

## 6. Sınırlar / notlar

- Bu görev **kod değiştirmedi**; P0/P1 maddeleri uygulama önerisidir.
- Push/deploy/SSH yapılmadı; commit yalnız yerel `night/slash-audit` dalında.
- Cron job'ı silmek için: `hermes cron remove 9ec01d014edd`
  (sarmalayıcı ve repo dosyaları kalır).
- Mevcut `kumiho-night-watchdog` job'ı bu görevden bağımsızdır; son çalışması
  `ImportError: RedirectRefusedError` ile düşüyor (gateway eski modül taşıyor
  uyarısı). Slash supervisor'u `--no-agent` olduğu için bu hatadan etkilenmez.
