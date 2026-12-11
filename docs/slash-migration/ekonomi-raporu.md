# F2 — Ekonomi Slash Geçiş Raporu

> Tarih: 2026-12-11
> Kapsam: `Commands/economy.py` (PLAN §2.1 F2, düğüm 61–96)
> Dal: `night/slash-ekonomi`

## Sonuç

| Ölçüt | Sonuç |
|---|---|
| Düğüm | 36/36 (2 grup + 34 komut) |
| Slash kaydı | 36/36 `hybrid_group` / `hybrid_command`; 30 kök + 6 alt komut |
| Türkçe açıklama | 36/36 (10–100 karakter, nokta ile bitiyor) |
| Parametre açıklaması | Tüm seçeneklerde dolu (`app_commands.describe`) |
| İlk satır defer | 36/36 (docstring sonrası ilk çalıştırılabilir satır) |
| Embed | 36/36 `core/embeds` fabrikaları; doğrudan `discord.Embed` / embed rengi yok |
| Autocomplete | deposit, withdraw, buy, sell, use, slots, gamble, roulette, blackjack, highlow, farm plant |
| Prefix paritesi | Adlar ve 20 takma ad korundu (`f.balance`, `f.dep`, `f.bj`, `f.farm plant`, …) |
| Yetki | `kumiho_check` tüm düğümlerde; alt komutlar kök anahtara normalize edilir |
| Regresyon | `tests/test_slash_economy.py` (18 test) + mevcut suite: 177 passed, 7 skipped |

## Eklenen/değişen dosyalar

- `Commands/economy.py` — slash + embed + defer + autocomplete + Türkçe metinler.
- `core/responses.py` — `respond()` / `defer()` sözleşmesi (PLAN §3.6).
- `core/embeds.py` — durum fabrikaları, palet, footer, timestamp (PLAN §3.2–3.4).
- `core/checks.py` — `_permission_key()` ile `perk color` → `perk` kök normalizasyonu.
- `main.py` — `setup_hook` sonuna `tree.sync()` bloğu (hibrit komutların Discord'da görünmesi için).
- `tests/test_slash_economy.py` — sözleşme ve yardımcı regresyon testleri.
- `tests/test_discord_ux.py` — highlow iade mesajı Türkçeleştiği için eşleşme güncellendi.
- `docs/slash-migration/PLAN.md` — F2 checklist satırları işaretlendi.

## Ephemeral kararları (PLAN §3.5)

| Görünürlük | Komutlar |
|---|---|
| Ephemeral | balance, deposit, withdraw, inventory, use, buy, sell, pay, profile, cooldowns, perk*, farm* |
| Herkese açık | daily, work, beg, fish, hunt, mine, shop, slots, gamble, roulette, blackjack, highlow, crime, scratch, rob, marry, divorce, leaderboard |

Hata yanıtları her durumda ephemeral'dir.

## Davranış notları

- `all` / `half` / `1k` / `1,250` miktar çözümlemesi eklendi; eski `all` davranışı korundu.
- `balance`, `inventory`, `profile`, `cooldowns` kişisel veri olduğu için ephemeral.
- Oyunlar (slots/blackjack/highlow/marry) kanal akışını korumak için herkese açık.
- `say`/`form_olustur` gibi F5 komutları bu dilimin dışında.

## Doğrulama komutu

```bash
python -m pytest -q
# 177 passed, 7 skipped
```

Canlı Discord smoke testi bu ortamda çalıştırılmadı (token/dağıtım bu görevin kapsamı dışında).
