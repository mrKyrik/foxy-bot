# Rank/Leveling Panel UX — Araştırma Raporu

**Tarih+Saat:** 2026-12-11 10:25 (Asia/Istanbul)
**Kart:** t_2098b2fb · **Dal:** `night/rank-panel-ux` · **Kapsam:** `Commands/leveling.py` (+ test/rapor). Moderasyon dosyalarına (`Commands/administration/moderation.py`, `setup.py`) dokunulmadı.

## 1. Mevcut durum (etki analizi)

### Komut kaydı — `Commands/leveling.py`
| Komut | Satır | Yetki | Not |
|---|---|---|---|
| `rank[@üye]` | 461 | `kumiho_check("public")`, 5s cd | Pillow rank kartı; yoksa embed fallback (490-498) |
| `level` (grup, alt komutsuz) | 614 | **check yok** | `LevelSetupView` açar (administration/setup.py:639, kalıcı `timeout=None`) |
| `level reward_add/remove/list` | 626/641/654 | `owner` | `level_rewards` tablosu + `_load_caches()` |
| `level multiplier_add/remove/list` | 674/688/699 | `owner` | |
| `level ignore_add/remove` | 720/734 | `owner` | |
| `level channel set/remove` | 754/765 | `owner` | |
| `level xp_rate set` | 781 | `owner` | |
| `level rank_bg` | 796 | `public`, 10s cd | Tek kullanımlık upload token + DM linki |
| `level rank_color <hex>` | 834 | `public` | Yalnızca `#`+uzunluk (4/7) doğrular; hex rakamları doğrulamaz |
| `level add @üye <miktar>` | 888 | `administrator` | Manuel XP ekleme (seviye taşırmalı) |
| `level remove @üye <miktar>` | 913 | `administrator` | Manuel XP çıkarma (negatifte seviye düşürür, 0 taban) |
| `leaderboard_xp` (alias: lb_xp, xplb, ranktop, toprank) | 850 | `public`, 5s cd | `LeaderboardView(ctx, rows, "xp")` |
| `leaderboard_voice` (alias: lb_vc, lbvc, sestop, ses_top, ses_rank) | 869 | `public`, 5s cd | `LeaderboardView(ctx, rows, "voice")` |

XP formülü: `_get_xp_needed(level) = 100*level² + 100` (satır 39-40). Pasif XP `on_message` (60s cd) + ses dinleyicilerinden gelir; panel bunlara dokunmaz.

### Çağıranlar
- `main.py:486-496,808` jenerik tarama ile `Commands.leveling` yüklenir; açık referans yok. `setup()` → `Leveling(bot)` (leveling.py:1064).
- `LeaderboardView`'un tek çağıranları yukarıdaki iki leaderboard komutu (866, 885). Başka `.py` çağıranı yok; `get_command`/`invoke` ile `rank`/`level` çağrısı yok.
- `LevelSetupView` çağıranları: `level` grubu (leveling.py:617,623) ve setup dropdown'ı (setup.py:1443). SetupView cog'u çağırmaz, tablolara doğrudan yazar ve `_load_caches()` çağırmaz (restart'a kadar stale cache riski — mevcut davranış, kapsam dışı).
- Kod dışı: `web/api/commands_list.json:258-308` statik listede `rank`+`level` alt komutları var (`leaderboard_voice` yok); `on_ready`'de `walk_commands()` DB registry'ye yazar (main.py:593-601) — yeni komut otomatik registry'ye girer.

### Moderasyon panel deseni (kopyalanacak / kaçınılacak)
- `ModPanelView` (moderation.py:955) kalıcı; açılış komutu `modpanel` `@kumiho_check("owner")`.
- Modal `on_submit` deseni: doğrulama önce, sonra `response.defer(ephemeral=True)` (829, 918), iş, `followup.send(ephemeral=True)`. Modal açan butonlar doğrudan `send_modal` (993-994, 1022-1023) — defer edilemez.
- **Tuzak:** Moderasyonda `interaction_check` YOK; kalıcı panelde herkes buton basabilir, koruma yalnızca cog decorator'larına kalıyor ve modal içinden doğrudan cog metodu çağrısı check'leri atlayabiliyor. Rank panelinde `interaction_check` (sahip id) + buton bazında admin kontrolü eklenecek.
- **Tuzak:** Sentetik ctx (`get_context` + `ctx.author` ezme) hack'i kopyalanmayacak; panel doğrudan cog helper'larını çağırır.

### Kırılma kanıtı (değişiklik öncesi)
- `python -c "import Commands.leveling"` → OK, Pillow var (ortamda discord.py 2.7.1).
- Mevcut testler (`tests/test_api_endpoints.py`, `test_backend_oracle.py`) `Commands.*` import etmez; unittest + `sys.path.insert(PROJECT_ROOT)` idiomu kullanılır. Cog testi yok — yeni panel testleri stub guild/db/member ile yazılacak.
- Değişiklik stratejisi: eski komut gövdelerindeki SQL/formüller birebir korunup ortak helper'a çekilecek; `LeaderboardView` imzası geriye uyumlu kalacak (yeni parametreler opsiyonel). Böylece davranış değişikliği yok.

## 2. Hedef desen (uygulanan)

Tek giriş: `f.rankpanel` (alias `f.rank_panel`) — guild-only, `kumiho_check("public")`, 5s cd.

Butonlar (sahip-dışı etkileşim `interaction_check` ile reddedilir; modal açmayanlarda ilk satır `defer(ephemeral=True)`):
1. 🎖️ **Rank Kartım** — `rank` komutuyla aynı kart render'ı (ortak `_render_rank_card`), ephemeral.
2. 📊 **XP Durumum** — level/xp/sıra embed'i (EmbedBuilder).
3. 🏆 **Liderlik Tablosu** — aynı SQL + `LeaderboardView` (sayfalama aynen).
4. 🎨 **Renk Değiştir** — modal (hex text-input) → `global_profiles.color_hex` (mevcut SQL).
5. 🖼️ **Arkaplan Yükle** — mevcut `rank_bg` token akışının aynısı, link ephemeral mesajda.
6. 🎁 **Rol Ödülü Ekle** *(admin)* — modal: seviye + rol (mention/ID/isim); onay butonu sonrası `INSERT OR REPLACE level_rewards` + cache tazeleme.
7. ⚡ **XP Ekle** / ➖ **XP Çıkar** *(admin)* — modal: kullanıcı (mention/ID) + miktar; onay sonrası mevcut `add/remove` aritmetiği (`compute_xp_after`/`_apply_xp_delta`).

Admin olmayan kullanıcıda admin butonları disabled.

## 3. Doğrulama
- `tests/test_rank_panel.py` (unittest, stub): pure helper'lar (hex/rol/üye ayrıştırma, XP aritmetiği — eski add/remove döngüleriyle eşdeğerlik), `_apply_xp_delta` sahte DB ile, `RankPanelView.interaction_check` + admin buton disabled durumu, `LeaderboardView` geriye uyumluluğu, eski komut kayıtlarının (rank/level/leaderboard_xp/voice) hâlâ varlığı.
- `python -m py_compile Commands/leveling.py`, test koşusu, `git diff` gözden geçirme.

## 4. Walkthrough
Sunucuda `f.rankpanel` yaz → panel embed'i açılır.
- "Rank Kartım": ephemeral rank kartı PNG'si (Pillow yoksa XP embed'i).
- "XP Durumum": level/sıra/XP embed'i. "Liderlik Tablosu": ephemeral sayfalı tablo (⬅️/➡️/🔍 aynen).
- "Renk Değiştir": modal → HEX sorulur, geçersizse hata, geçerliyse anında uygulanır. "Arkaplan Yükle": aynı 15dk tek kullanımlık link, ephemeral mesajda.
- (Admin) "Rol Ödülü Ekle": modal (seviye + rol) → onay embed'i → ✅ yazarsa ödül kaydedilir, cache tazelenir. "XP Ekle/Çıkar": modal (kullanıcı + miktar) → onay → uygulanır.
- Başkası panel butonuna basarsa interaction_check reddeder; admin olmayanlarda admin butonları kapalıdır.
Eski yollar: `f.rank`, `f.level ...`, `f.leaderboard_xp/voice` aynen çalışır. Commit: bu dalın HEAD'i. Push/deploy yapılmadı.
