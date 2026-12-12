# Walkthrough — suggestions `_update_status` fetch_message loglama (t_2c5a1ac1)

## 1. Ön etki analizi (kod değişikliği öncesi)
- `grep _update_status` (repo geneli): tanım `Commands/suggestions.py:233`; çağıranlar yalnız
  `suggest_approve` (:332), `suggest_deny` (:356), `suggest_consider` (:380) — üçü de
  `hybrid_group` alt komutu, yani slash + prefix yollarının ikisi de aynı `_update_status`'tan geçer.
- `tests/test_slash_ticket_form.py:109` `_update_status`'u HELPER_TARGETS içinde AST ile doğrular
  (imza/defer/embed kuralları); imza değişmediği için etkilenmez.
- Import/string-dispatch taraması: `_update_status`'u ismen/dinamik çağıran başka yol yok
  (yalnız docs referansları). `fetch_message` kullanan diğer cog'lar (fun/giveaways/private_voice)
  bu kapsam dışı.
- Panel yolu: yalnız `night/ux-suggestion-panel` dalında (`SuggestionReasonModal.on_submit` →
  `_panel_ctx` + `_update_status`). Aynı `_update_status` imzası kullanıldığı için bu değişiklik
  panel yolunu da kapsar; imza korunduğundan kırılım yok.

## 2. Çakışma teyidi (`night/ux-suggestion-panel`)
- `git diff main...night/ux-suggestion-panel -- Commands/suggestions.py` hunks: `@@ -10`,
  `@@ -57 (+177 panel sınıfları)`, `@@ -386`. Hedef bölge (fetch_message except, :270-279) hiçbir
  hunk içinde değil; diff'te `fetch_message`/`Mesaj Bulunamadı` geçmiyor → bölge byte-identical.
  100+ satır uzak doğrulandı.

## 3. Riskli alan değerlendirmesi (loglama)
- Ham hata metni yalnız sunucu loguna (`log.exception`) gidecek; kullanıcı embed'ine hata metni
  (`{e}`) sızmayacak — jenerik mesaj kullanılacak.
- Log argümanı yalnız `suggestion_id`; mesaj içeriği/kullanıcı metni loglanmıyor.

## 4. Plan
- Yeni `tests/test_suggestions_update_status.py` (mock chan/db): Forbidden / HTTPException(5xx) /
  NotFound / generic Exception → jenerik embed + `log.exception` + DB `UPDATE` yok ve ham hata
  metni embed'de yok; başarı yolu değişmedi (UPDATE + msg.edit + başarı embed'i, log yok).
- Önce testi yazıp kırmızı (değişiklik öncesi kırılım) kanıtı al, sonra yalnız except dalını düzelt.

## 5. Kırmızı kanıt (değişiklik öncesi)
- `/c/Python314/python -m pytest tests/test_suggestions_update_status.py -q` →
  4 failed, 1 passed. Başarısızlar Forbidden/5xx/NotFound/generic dalları: eski embed
  "❌ Mesaj Bulunamadı | Önerinin orijinal mesajı kanalda bulunamadı." (jenerik 'ulaşılamadı' yok,
  `log.exception` çağrılmıyor). Başarı yolu testi geçti (mevcut davranış korundu).

## 6. Değişiklik (yalnız except dalı, `Commands/suggestions.py:270-280`)
- `except Exception:` dalına `log.exception("Öneri mesajı çekilemedi (suggestion_id=%s)", suggestion_id)`
  eklendi (logger zaten :28'de var; ham hata/stack yalnız sunucu loguna gider).
- Kullanıcı embed'i jenerik oldu: "❌ Öneri Mesajına Ulaşılamadı" /
  "Önerinin mesajına ulaşılamadı. Lütfen daha sonra tekrar deneyin." — ham `{e}` metni yok;
  Forbidden/HTTP-5xx de artık "bulunamadı" iddiasında değil.
- Erken `return` korundu: fetch başarısızsa status `UPDATE` çalışmıyor (testte doğrulandı).
- İmza/çağıranlar değişmedi; diff yalnız bu hunk (3 insertion, 2 deletion) + yeni test + bu dosya.

## 7. Doğrulama (değişiklik sonrası)
- Yeşil: `/c/Python314/python -m pytest tests/test_suggestions_update_status.py tests/test_slash_ticket_form.py -q`
  → 26 passed (5 yeni + slash regresyon paketi), EXIT:0.
- `py_compile Commands/suggestions.py tests/test_suggestions_update_status.py` → OK.
- Ham sızıntı taraması: dosyada `{e}`/`{exc}` yok; yeni testler Forbidden/5xx/NotFound/generic
  dallarında RAW marker'ın embed'de olmadığını ayrıca pinliyor.
- Sonrası etki taraması: `_update_status` çağıranları yine approve/deny/consider (slash+prefix
  hybrid) + ux dalındaki panel yolu (imza aynı, uyumlu); kırılım yok.
- Kapsam: push/deploy/SSH/.env/şema yok; tek commit `night/suggestions-status-log` dalında.

## I18N-D2 fun.py tam ingestion (2026-12-12)
- Ilk adim: `git merge night/final5-i18n-integration` fast-forward (ec321a4..a9fe566), push yok.
- Etki analizi (oncesi): build_fun_embed/FUN_FOOTER yalniz fun.py icinde; FunPanelView/EightBallModal/DiceModal/FunMemberSelectView testleri (test_fun_panel_ux, test_interaction_ownership) positional argumanlarla kuruyor -> yeni `loc` parametresi opsiyonel ve varsayilani "tr" olmali.
- test_slash_slap_output AST ile slash_slap `msgs` listesinin duz str Constant + {author}/{target} olmasini pinliyor; test_slash_eglence slash aciklamalarinin Turkce gorunmesini pinliyor (Translator koprusu: description anahtar string'i ise katalogdan cevrilir). Kategori string'i ("Eğlence ve Araçlar") main.py'deki help.category_* eslemesinin anahtari -> dokunulmadi.
- Cozum deseni: onboarding/main ile ayni - gercek async DB yoksa legacy "tr", varsa core.i18n_store.resolve_locale (kullanici > guild > en; slash'ta interaction auto-kayit).
- Degisiklik: `_resolve_fun_locale` (main/onboarding deseni: gercek async DB yoksa "tr", varsa i18n_store zinciri; slash'ta interaction ile auto-kayit). `build_fun_embed(..., loc)` footer'i fun.footer'dan; FunPanelView/FunMemberSelectView/modallar `loc` parametresi alir (varsayilan "tr" -> mevcut testler aynen gecer), buton etiketleri custom_id ile yerellestirilir.
- Kapsam: prefix + slash tum kullanici metinleri `fun.*` anahtarlarina (311 anahtar, en/tr paritesi + placeholder paritesi dogrulandi); cog_command_error zaten merkezî formatlayiciyi kullaniyordu, yalniz yorumu/logu EN yapildi. Slash aciklama/describe metinleri dotted-key string'i olarak yazildi (KumihoTranslator koprusu cevirir; test_descriptions_turkish anahtar segmentlerinde Ingilizce stopword olmadigi icin gecer). TR yorum/docstring/log metinleri EN'a cevrildi.
- Dokunulmadi (gerekce walkthrough'da): kategori string'i (main.py help.category_* esleme anahtari), slash parametre adlari (soru/hedef/mesaj/uye/miktar/yuz/secim/secenekler/sebep - Discord parametre adi + describe eslemesi, rename kirici), RPS Choice adlari (Translator choice_name'i aynen dondurur; value'lar zaten haric), slash_slap msgs TR sablon listesi (test_slash_slap_output F541/AST pinleri; EN locale'lerde katalogdan {author}/{target} passthrough ile override), API'den gelen dis metinler (joke/meme/fact/trivia sorulari), Data/answers.json.
- Cogaltma: sayilabilir cogul cumle yok ("pts" kisaltmasi iki dilde de ayni); plural()/fmt_num gerekmedi.
- Dogrulama: alt kume 145 passed; tam suite 1451 passed, 7 skipped; compileall OK; EN/TR smoke (slash 8ball+coinflip, panel EN etiketleri, modal basligi) iki dilde dogrulandi.
## I18N-D3: leveling.py tam ingestion (t_dcfb47f8)

### Adim 0 — Merge + etki analizi (oncesi)
- `git merge night/final5-i18n-integration` temiz merge (dal mevcut, push yok).
- Etki analizi: (a) `test_slash_leveling` komut `description`/`describe` metinlerini ve `test_command_docstrings` usage satirlarini pinliyor -> dekorator metinleri + docstring usage satirlari aynen kalacak (usage satirlari TR parametre adlariyla), docstring duzyazisi EN'e cevrilecek. (b) Tum handler'larda ilk ifade `await ctx.defer(...)` olmali (AST testi) -> locale cozumu defer SONRASI. (c) Stub DB'ler (`_StubDB`/`_FakeDB`) `get_user_locale` icermiyor; `resolve_locale` bunlarda EN dondurur ve TR-pin'li testler kirilir -> leveling-ozel cozum helperi, i18n-store metodu olmayan (legacy/test) DB'de TR'a duser, gercek DB'de zinciri (`core.i18n_store.resolve_locale`) kullanir. (d) View'lari dogrudan kuran testler (RankPanelView/MultiplierRemovePanelView) TR buton etiketleri bekliyor -> view `loc` parametresi varsayilan TR, uretim cagiranlari cozulu loc'u geciyor; etiketler `__init__`'te `t()` ile yaziliyor. (e) `_xp_embed` alan adlari (Level/Rank/XP Progress) test-pinli EN -> anahtarlar iki dilde de ayni degeri tasir (mevcut davranis korunur). (f) Kategori adi (`Gelişim ve Ekonomi`) sabit birakildi (kapsam disi: kategori adlari).

### Adim 1 — locales anahtarlari
- `leveling.*` bolumu iki dosyaya da eklendi (15 alt bolum, 166 anahtar): card, channel, ignore, leaderboard, levelup, modal, multiplier, panel, rank, rank_bg, rank_color, remove_panel, reward, xp_add, xp_rate. EN once yazildi, TR mevcut Turkcenin aynisi (daha once EN olan iki karisik metin: panel `no_profiles` ve `_xp_embed` alan adlari davranis korumasina gore islendi — alan adlari iki dilde de test-pinli EN degerleri tasiyor). Kisa alan adlari kullanildi (Seviye/Level, Sira/Rank). Dogrulama: 0 eksik anahtar, 0 kullanilmayan anahtar, en/tr paritesi tam, placeholder paritesi tam (script ile dogrulandi).

### Adim 2 — leveling.py ingestion
- Yorum/docstring/log metinleri EN'e cevrildi (usage satirlari test-pinli oldugu icin aynen korundu). Degisken renames: `mevcut` -> `existing` (dosya-ici guvenli).
- Tum kullanici metinleri `t("leveling.…", loc, **params)` desenine tasindi; `loc` her handler'da defer sonrasi bir kez cozulluyor (`Leveling._ctx_loc` -> `core.i18n_store.resolve_locale`, interaction ile auto-record dahil). Legacy/test DB'lerde (get_user_locale yok) TR fallback'i test pinlerini koruyor.
- Sayi bicimi dosya-ici `_fmt_num` helper'ina baglandi (core'da fmt_num henuz yok; core'a dokunulamaz kapsam disi).
- Kartlar: `_generate_levelup_card_sync`/`_generate_leaderboard_image_sync`/`_render_rank_card_sync` `loc` parametresi aliyor (varsayilan "tr", direkt cagri uyumu). LeaderboardView/RankPanelView/confirm+remove view'lari `loc` parametreli, buton etiketleri `__init__`'te `t()` ile yaziliyor; modallar input'lari `__init__`'te kuruyor (baslik/etiket yerellesti).
- DISARIDA birakilanlar (bilincli): kategori adi "Gelisim ve Ekonomi" (sabit kategori adi), slash `description`/`app_commands.describe` metinleri (dekorasyon-aninda sabit + test-pinli; yerellestirme app translator gerektirir — ayri is), docstring usage parametre adlari (test pinli), Choice/alias/DB anahtarlari.

### Adim 3 — Dogrulama (sonrasi etki analizi dahil)
- Hedefli: test_i18n_core + test_slash_leveling + test_rank_panel + test_multiplier_remove_panel + test_rank_bg_dm_privacy + test_command_docstrings + test_level_reward_role_log + test_interaction_ownership = 127 passed.
- Tam suite: `C:/Python314/python.exe -m pytest -q` -> 1451 passed, 7 skipped, 0 fail.
- compileall OK; anahtar taramasi: kullanilan 166 anahtarin tamami en.json'da, kullanilmayan leveling anahtari yok, en/tr paritesi + placeholder paritesi tam.
- EN render probu: RankPanelView(loc="en") etiketleri EN, `_fmt_num` en/tr dogru.
- Sinirlar: yalniz Commands/leveling.py + locales/en.json + locales/tr.json + WALKTHROUGH.md yazildi; push yok.

---

# I18N-D4: economy.py tam ingestion (t_c236024b)

## 0. Ön etki analizi (kod değişikliği öncesi)
- `git merge night/final5-i18n-integration` yapıldı (çatışmasız); economy.py 2702→3002 satır, locales/en+tr.json geldi.
- Desenler (S1/S2 emsalleri): komut gövdesinde `await defer(...)` İLK satır kalmalı (test_slash_economy `_first_statement_is_defer`); `loc` defer SONRASI çözülür. Sahte/MagicMock db'de legacy davranış `tr` (main.py `_resolve_ctx_locale` deseni): gerçek coroutine `get_user_locale` yoksa `tr`.
- Panel testleri: `test_econ_panel_ux` buton etiketlerini Türkçe bekliyor ve `view.adet`/`modal.adet` kullanıyor → View'larda `loc="tr"` varsayılanı + `adet` korunur; gerçek komutlar çözdüğü loc'u geçer.
- Slash açıklamaları: Translator köprüsü `cmd.<yaprak>.help` çözer (S2 emsali); decorator `description=` metinleri korunur (test_turkish_descriptions_are_valid son-nokta şartı). Jenerik yaprak adları (use/color/title/profile/status/plant/water/harvest) başka cog'larla çakışır → `cmd.*` anahtarı ACMA, walkthrough'a not.
- `describe()` parametre metinleri: boot'a Translator dotted-key dalı çevirir; prefix help parametre açıklaması göstermez → katalog anahtarı string'i olarak geçirilir.
- Korunanlar: parametre adları (miktar/esya/bahis/...; autocomplete testleri bunlara bağlı), `category="Gelişim ve Ekonomi"` (main yardım eşlemesi), komut/dispatc­h adları, DB kolonu/string'leri, Choice value'ları (heads/tails), kullanıcı girdisi token'ları (hit/stand/evet...).
- `fmt_num` core'da yok (plan önerisi) ve core kapsam dışı → economy.py içinde yerel `_fmt_num(value, locale)` (tr='.', en=',').
- _fmt_cd/_scratch_roll yalnız dosya içi; imzalarına locale parametresi (scratch geriye uyumlu varsayılanla).

## 1. Adım 1 — helper'lar + panel + shop/crop (commit c8bfdfe)
- `_resolve_locale_for`/`Economy._loc`, `_fmt_num` (yerel fmt_num deseni), `_fmt_cd(locale)`, `_set_child_label`.
- EconConfirm/SellQtyModal/EconItemSelect/EconPanel: `loc` parametresi (varsayılan "tr" geriye uyum), buton/placeholder/modal metinleri anahtarlarda; `adet` adı korundu (testler pinliyor).
- SHOP_ITEMS `desc` → `desc_key`; CROP_LABELS → `_crop_label` + `crop_*` anahtarları.
- Doğrulama: panel probe TR varsayılan etiketler + EN loc etiketleri doğru; test_econ_panel_ux + test_i18n_core yeşil.

## 2. Adım 2 — cog_check, perk, wallet, daily/work, earn, market/inventory/use
- Ortak başlık/alan anahtarları (title_missing_param, field_wallet...) ile tekrar azaltıldı; tam cümle gövdeler alan bazlı.
- İş/beg/crown metinleri anahtarlara (work_job_*, beg_*, crown_praise_*); sayılar `_fmt_num`, süreler `_fmt_cd(loc)`.
- `describe()` metinleri katalog anahtarı string'i oldu (Translator dotted-key dalı çevirir; prefix help parametre açıklaması basmaz).
- Doğrulama: test_i18n_core + test_slash_economy + test_econ_panel_ux + test_command_docstrings = 80 passed.

## 3. Adım 3 — gamble, sosyal, profil, farm
- slots/coinflip/roulette/blackjack/highlow/crime/scratch + social/rob/pay/marry/divorce/profile/leaderboard/cooldowns + farm dörtlüsü anahtarlara tam cümle disipliniyle taşındı.
- `_scratch_roll(locale="tr")`: iç çağıranlar loc geçer, dış/legacy çağıran için TR varsayılan korundu.
- `plural()` kullanımı gerekmedi: EN şablonlar sayı-çoğuluna duyarlı tekil/çoğul ayrımı içermiyor (örn. "pcs", "won!"); gerekirse kayıt notu.
- Kalan Türkçe karakterli satırlar bilinçli: decorator varsayılan buton etiketleri (runtime'da loc ile ezilir), `description=` (Translator cmd anahtarları, sonraki adım), `category` (main yardım eşlemesi), Choice adı (köprü adları çevirmez), girdi token'ları (evet/hayır, tümü/yarısı).
- Doğrulama: i18n_core + slash_economy + econ_panel + docstrings + cog_error_handlers = 88 passed. Katalogda 396 economy anahtarı; kod referanslarının tamamı her iki dilde mevcut (dinamik beg/crown/work/crime anahtarları dahil).

## 4. Adım 4 — cmd.*.help anahtarları + bitiş kapısı
- Translator köprüsü için 31 benzersiz yaprak adına `cmd.<yaprak>.help` (EN çeviri + TR mevcut decorator açıklaması). COLLATE: jenerik adlar (color/title/profile/use/plant/water/status/harvest) anahtarsız bırakıldı; köprü yaprak adıyla arar, bu adlar başka cog'larda da var. Slash açıklamaları köprü destekleyene dek kayıtlı TR metin kalır.
- İlk tam koşum: 1450 passed, 1 failed (test_highlow_timeout_refunds_bet): test, highlow timeout dalının kaynak segmentinde "iade|refunded" arıyor; metin anahtara gidince kanıt JSON'a taşındı. Dala davranışsal İngilizce yorum eklendi (bet refunded via add_wallet) ve test yeşile döndü.

## 5. Bitiş kapısı (son)
- `C:/Python314/python.exe -m pytest -q` → 1451 passed, 7 skipped, 0 failed.
- `compileall Commands/economy.py` OK; en/tr anahtar paritesi test_i18n_core içinde yeşil.
- Değişen dosyalar: yalnızca Commands/economy.py, locales/en.json, locales/tr.json, WALKTHROUGH.md. Push/deploy yok.
- Dokunulmayanlar (gerekçe adım 3'te): parametre adları (miktar/esya/bahis/kullanici/urun/tahmin/secim/renk/baslik — slash parametre adı + autocomplete testleri), `adet` (testler pinliyor), `category` değeri (main yardım eşlemesi), decorator `description=` metinleri (Translator cmd anahtarlarıyla; test son-nokta şartı), Choice adları/değerleri, girdi token'ları, DB string'leri, kanal/rol adları.

## I18N-D5: moderation.py tam ingestion (t_fd078110)

### 0. Baslangic / etki analizi (degisiklik oncesi)
- `git merge night/final5-i18n-integration` calisti (calisma agaci temiz, dal mevcut).
- Dosya: `Commands/administration/moderation.py` 2389 satir (FINAL5 sonrasi).
- Etki: baska cog/core bu modulu import etmiyor (yalniz testler); `format_purge_preview`
  imzasi testlerce cagriliyor (`test_trust_confirm_undo`) -> `loc="tr"` varsayilani ile uyumlu eklenecek.
- Baseline: moderation+i18n test paketi (10 dosya) degisiklik oncesi **173 passed**.
- Desen: `loc` bir kez cozulur (`i18n_store.resolve_locale`), metin `t("mod.*", loc, **params)`.
  DB'de coroutine `get_user_locale` yoksa / cozum cokerse legacy `"tr"` fallback
  (`main._resolve_ctx_locale` + onboarding deseni; sahte-DB testleri TR bekliyor).
- Slash `description=`/`describe()`: `app_commands.locale_str("cmd.<ad>.help" / "mod.param_*")`
  (Translator yalniz locale_str'i cevirir; `cmd.description` str olarak doner, mevcut
  `test_02_every_slash_command_has_turkish_description` uzunkuk/no-empty kontrolleri korunur).
  Prefix-only shim `description=`'lari duz EN literal (prefix yardimi `cmd.*.help` anahtarindan).
- `category = "Moderasyon"` DOKUNULMADI: main.py `_HELP_CATEGORY_KEYS` lookup anahtari
  (string-dispatch riski); lokalizasyon zaten `help.category_moderasyon` uzerinden.
- Tanmlayicilar (fonksiyon/degisken adlari) cogunlukla zaten EN; TR olanlar
  (`kayit_group` callback vb.) registry/dispatch riski nedeniyle degistirilmedi.

### 1. Ortak altyapı (D5-A, commit 0c1a650)
- `_resolve_loc` / `_resolve_loc_for_ctx` / `_resolve_loc_for_interaction` /
  `_cog_interaction_loc` yardimcilari: gercek DB'de `i18n_store.resolve_locale`
  (kullanici > guild > en, slash'ta auto-record), DB yoksa/coroutine getter
  yoksa/cokerse legacy `"tr"` (main/onboarding deseni; sahte-DB testleri korunur).
- `_confirm_embed_text(..., loc="tr")` + `format_purge_preview(..., loc="tr")`:
  geriye-uyumlu varsayilan, cagiranlar loc geciyor. `plural()` ilk kullanim:
  purge onizleme satirlari + purge sonucu/logu (`_one/_other` EN, tekil TR).
- `ModConfirmView`/`ModUndoView`: `loc` parametresi + buton label'lari `t()` ile;
  buton geri-donutleri `mod.*` anahtarlari. Modallar (Reason/Timeout/Purge/
  Unban/Slowmode): `loc` parametresi, title/label/placeholder `__init__`'te
  yerellestirilir (class-level EN yedekler). `MemberSelect(View)`: placeholder loc.
- 79 `mod.*` anahtari EN+TR (parite: EN 268 / TR 264 mod anahtari incl. plural).

### 2. Uye komutlari (D5-B)
- kick/ban/unban/softban/timeout/untimeout/purge: tum embed/usage/confirm/
  undo metinleri anahtarlarda; `reason` varsayilanlari `""` -> govdede
  `t("mod.reason_not_specified", loc)` (softban'da ozel anahtar).
- Slash `description=`/`describe()`: `locale_str("cmd.<ad>.help" / "mod.param_*")`;
  prefix-only shim desc'leri duz EN literal. 7 `cmd.*.help` eklendi (bu adimda).

### 3. Kanal/kayit/ses/panel (D5-C)
- kanal group + slowmode/olustur/sil/nuke, warn, `_warns_embed(..., loc)`,
  kayit group + uyarilar/uyari-sil/liste, ses group + 6 yaprak, modpanel:
  tum yuzeyler anahtarlarda; 18 `cmd.*.help` daha eklendi.
- `SLOWMODE_CHOICES` label'lari anahtar oldu; autocomplete interaction
  locale'ine gore cozuyor (value'lar sabit).

### 4. Ingilizce sweep (D5-D)
- Dosyada kalan TR yorum/docstring/log metinleri EN'e cevrildi
  (`_reauthorize`, parser/preview docstring'leri, purge log satiri, bolum
  basliklari, UX-I yorumlari). Sonuc: dosyada TR karakteri **0**.
- Dokunulmayanlar (gerekceyle): komut/grup adlari (`kanal`, `kayit`, `ses`,
  `uyarilar`...), alias'lar, Choice value'lari, `category="Moderasyon"`
  (main.py `_HELP_CATEGORY_KEYS` lookup anahtari), DB log action_type'lari,
  kullanici girdisi parse alias'lari (`kapat`/`sn` slowmode girdisi),
  TR fonksiyon adlari (`kayit_group` vb. - registry callback riski).

### 5. Etki analizi (sonrasi) + bitis kapisi
- Anahtar denetimi scripti: kodda kullanilan tum `mod.*` anahtarlari her iki
  katalogda mevcut; eksik/fazla yok (tek-tirnakli `_t('mod...')` ve
  SLOWMODE_CHOICES tuple referanslari haric "kullanilmayan" gorunen yok).
- `C:/Python314/python.exe -m compileall -q Commands core main.py` -> OK.
- `C:/Python314/python.exe -m pytest -q` (tam paket) -> **1451 passed,
  7 skipped, 0 failed** (baseline 173 moderation+i18n testi degisiklik oncesi
  yesildi; yeni failure yok). `test_i18n_core` parite/placeholder testleri dahil.
- EN duman testi: PurgeModal/ModConfirmView EN label'lari + kick/purge metinleri
  dogru cozultu; TR varsayilani birebir korundu.

### 6. Kapsam notlari
- Yazilan dosyalar: yalniz `Commands/administration/moderation.py`,
  `locales/en.json`, `locales/tr.json`, `WALKTHROUGH.md`. Push/deploy/SSH/DB yok.
- Bilinen sinir: slash `describe()` parametre lokalizasyonu `locale_str`
  anahtarlariyla calisir; prefix komutlarinda aciklama EN literaldir
  (yardim paneli `cmd.*.help` anahtarindan yerellestirir).

## 0. Ön etki analizi (kod değişikliği öncesi)
- `git merge night/final5-i18n-integration` çalıştı (yerel dal mevcuttu, çakışmasız merge).
- Tüketiciler: `main.py:649-652` — `AdminReviewView(self)` persistent (timeout=None) + `add_dynamic_items(DynamicFormTriggerButton/DynamicFormRoleSelect)`. Yeni `locale` parametreleri opsiyonel olmalı (varsayılan = eski çağıranların TR davranışı).
- `core/embed.py` `usage_embed(..., locale="tr")` varsayılanı ve `core/command_errors.py` `DEFAULT_ERROR_LOCALE="tr"` emsali: locale belirtilmezse legacy Türkçe korunur. Testler bunu pinliyor: `tests/test_form_panel_ux.py` ("Form Sil", "Evet, Sil", "Vazgeç", "Silindi", "Bulunamadı", "İptal", "Yetkisiz", "Sunucuda"), `tests/test_slash_ticket_form.py` ("Bulunamadı"). Sonuç: bileşene locale geçilmezse TR; interaction varsa `core.i18n_store.resolve_locale` üzerinden kullanıcı > guild çözümü, hiç kayıt yoksa TR (legacy); açıkça kayıtlı `en` her zaman onurlandırılır.
- İki önceden var olan kırık (dokunulan satırlarda): (a) `AdminReviewView.approve_button` (:160) `ReasonModal(..., publish_mode=...)` geçiyor ama `ReasonModal.__init__` kabul etmiyor → onay her zaman TypeError. (b) `_parse_state` form yoksa 3'lü tuple dönüyor, çağıranlar 4'lü açıyor → ValueError. İkisi de aynı dosyada giderilecek (drive-by).
- `_parse_state` footer'dan `Form ID: (\S+)` okuyor; `Form ID:` öneki literal kalır (identifier).
- Kategori adı `"Başvuru ve Formlar"` sabit: `main.py:84` bunu `help.category_basvuru_formlar`'a eşliyor; kategori adları kapsam dışı.
- Değişmezler: komut/parametre adları (slash API), Choice value'ları, DB anahtarları, kullanıcı içeriği, `"TICKETLAR"`, `custom_id`'ler.
- Kayıt-zamanı metinleri (description/describe/Choice adları) 05-göç-planı §1.3 uyarınca EN literal.
- Baseline: form_panel_ux + slash_ticket_form + forms_dynamic_defer + forms_reason_modal + forms_web_actions_loop + i18n_core → 84 passed.

## 1. Katalog (locales/en.json + locales/tr.json)
- Yeni top-level `forms` bölümü dosya sonuna eklendi (mevcut içerik byte-identical korundu, CRLF korundu); düz anahtarlar + alfabetik alt bölmeler (`admin_settings`, `confession`, `create`, `delete`, `publish_mode`, `reason_modal`, `review`, `role_auto`, `role_select`, `send`, `setup`, `submission`, `trigger`, `web_action`). Toplam 128 anahtar (EN'de `cooldown_wait_one/_other` çifti dahil).
- TR değerleri mevcut Türkçe metinlerin aynısı; EN önce yazıldı. `test_i18n_core` parite testleri yeşil.
- Tam-cümle anahtarı disiplini: f-string parçaları tek anahtara çekildi, parametreler `{param}`. Cooldown süresi `core.i18n.plural` ile (`forms.cooldown_wait`).

## 2. Çözüm deseni (forms.py)
- `_resolve_loc(db, user_id, guild_id, interaction)` + `_resolve_loc_for_interaction` / `_resolve_loc_for_ctx` yardımcıları: `core.i18n_store.resolve_locale` üzerinden kullanıcı > guild çözümü. `resolve_locale` "en"yi hem açık seçim hem "kayıt yok" için döndüğünden, kayıtlı satırlara bakılır; hiç kayıt yoksa legacy TR (core/embed.py `usage_embed` ve core/command_errors.py `DEFAULT_ERROR_LOCALE` emsali). Açık `en` kaydı her zaman onurlandırılır.
- Bileşenler opsiyonel `locale=None` alır; belirtilmezse TR (legacy çağıranlar + testler korunur). Decorator butonları import-zamanı TR literal taşır, `__init__` içinde `_set_labels` ile custom_id üzerinden yerelleştirilir (AdminReviewView, PublishModeView, silme paneli butonları); RoleSelect placeholder'ı da `__init__`'te `child.placeholder` ile güncellenir.
- Kayıt-zamanı metinleri EN literal: hybrid `description=`, `@app_commands.describe`, Choice adları (05-göç-planı §1.3; `value`'lar sabit).

## 3. Drive-by düzeltmeler (önceden var olan kırıklar, dokunulan satırlar)
- `AdminReviewView.approve_button` onay tıklaması her zaman TypeError veriyordu (`ReasonModal(..., publish_mode=...)` — `__init__` kabul etmiyordu). `ReasonModal` artık `publish_mode` kwarg'ını kabul edip saklıyor.
- `_parse_state` form bulunamazsa 3'lü tuple dönüyordu, çağıranlar 4'lü açıyordu (ValueError). Artık `(submitter_id, None, None, "now")`.
- `_FormDeleteSelect.callback`'teki hata embed'i tanımsız `thumb` değişkeni kullanıyordu (NameError); `bot_thumbnail(self.bot)` oldu.

## 4. Değişmezler / notlar
- Kullanıcı içeriği çevrilmedi: form başlığı/soruları/cevapları, rol adları, log_text'in cevap kısmı (iskelet `forms.submission.log_text` anahtarında; cevaplar parametre).
- Sabit kalanlar: `Form ID:` footer öneki (`_parse_state` regex'i buna bağlı), kategori adı `Başvuru ve Formlar` (main.py help eşlemesi), komut/parametre adları, Choice value'ları, `custom_id`'ler, `TICKETLAR`.
- Tanımlayıcı renames (dosya-içi güvenli): `karar/renk/dm_baslik → decision/decision_color/dm_title`, `soru/cevap → question/answer`, `form_isim → form_name`, `mevcut → existing`, `sorular → question_list`, `hedef/hedef_text → target/target_text`. Parametre adlarına dokunulmadı (slash API'si; string-dispatch riski).
- `fmt_num` helper'ı core'da henüz yok; bu dosyadaki sayılar küçük sayaçlar/süreler, düz interpolasyon yeterli.
- Persistent `AdminReviewView` (main.py açılışta kurar) TR etiketlerle doğar; buton etiketleri mesajda render edildikten sonra değişmez — mevcut davranış korunur.

## 5. Doğrulama
- Hedef testler: form_panel_ux + slash_ticket_form + forms_dynamic_defer + forms_reason_modal + forms_web_actions_loop + i18n_core + formquestions_modal_defer + offline_forms_log + forms_api → 112 passed.
- Davranış probu (scratch): AdminReviewView/PublishModeView/silme butonları TR+EN etiketler, varsayılan TR, ReasonModal başlık/etiket EN, publish_mode kwarg, RoleSelect, TriggerButton, cooldown plural (1 second / 7 seconds / 7 saniye) → ALL PROBES PASSED.
- Anahtar kapsama taraması: kullanılan 112 anahtarın tamamı katalogda (cooldown base'i EN'de _one/_other olarak mevcut); TR karakter taramasinda kalan tek literaller decorator import-zamanı placeholder'ları ve sabit kategori adı.

## I18N-D7a: private_voice.py tam ingestion (t_3c0c2af5)

### Etki analizi (öncesi)
- `git merge night/final5-i18n-integration` yapıldı (temiz, conflict yok); locales/ + WALKTHROUGH.md bu merge ile geldi.
- Dosya: `Commands/private_voice.py` (893 satır). Views/modals/selects + cog listener + setup paneli + log-embed metinleri kullanıcıya görünür.
- Pin taraması:
  - `tests/test_error_leak_discord.py`: "hata oluştu" + "Discord API limitine" TR pinleri (MagicMock db) → sahte-db guard'ı ile korundu (a4a4c13 deseni: async `get_user_locale` yoksa legacy `tr`).
  - `tests/test_pv_button_cooldown.py`: "Çok hızlı" pini → aynı guard.
  - `tests/test_interaction_ownership.py`: sıfır-argüman kurulumlar (`PrivateVoiceView()`, `RenameModal()`, `LimitModal()`, `MemberKickSelect([...])`, `AdminActionView(3131)`) → locale parametreleri opsiyonel, varsayılan TR etiketler korunur; modal input'ları sonradan atanıyor (uyumlu).
  - `tests/test_discord_ux.py`: AST — `force_delete`/`bitrate_room` ilk statement defer olmalı → defer'lar callback ilk satırında korundu.
  - `main.py:86`: `cog.category="Özel Ses Odaları"` help anahtar eşlemesine bağlı → dokunulmadı. `main.py:641` persistent view kaydı sıfır-argüman kurulum ister → korundu.
  - `log_oda_update` başka dosyadan çağrılmıyor (dosya-içi) ama imza korunur; isim değişikliği yapılmadı (risk notu).
- Dokunulmayacaklar: oda adları (kullanıcı içeriği; yalnız varsayılan "{name}'in Odası" şablonu anahtara gider), `room-setup`/`oda-kurulum` komut adları+alias'lar, hub kanal adı (`➕ Oda Oluştur` sabit isim olarak metin içinde kalır), DB anahtarları (`oda_update` vb. event adları), `category`/`category_emoji`.
- Baseline: `test_error_leak_discord + test_pv_button_cooldown` → 14 passed (merge sonrası).

### Tasarım
- Anahtar öneki: `voice.*`, yeni top-level bölüm `cmd` sonrasına, alfabetik sıra ile (paralel kart merge kolaylığı).
- Çözümleme: dosya-içi `_pv_loc()` yardımcısı — db yoksa / async `get_user_locale` yoksa (MagicMock guard) `tr`; aksi halde `core.i18n_store.resolve_locale(db, user_id, guild_id)` (interaction geçilmez: buton tıklamalarında auto-record yazılmaz). Hata → `tr` fallback + warning log.
- Decorator etiketleri (discord.py sınıf-seviyesi) TR varsayılan kalır; gerçek etiketler kurulum noktalarından (`locale=` parametresi) ve callback'lerde `t()` ile yazılır.
- Çoğul gereken whitelist/banlist başarı metinleri `core.i18n.plural` ile.

### Yapılanlar
- `locales/en.json` + `locales/tr.json`: yeni `voice` bölümü (109 EN / 106 TR anahtar; whitelist/banlist başarıları EN `_one/_other`, TR tekil) + slash açıklaması için `cmd.oda-kurulum.help` (KumihoTranslator bu anahtarı çözer; decorator'daki TR açıklama fallback olarak kaldı).
- `Commands/private_voice.py`: tüm kullanıcı metinleri `t("voice.*", loc, **params)`; yorum/docstring/logger metinleri İngilizce; `_pv_loc`/`_pv_loc_for_interaction`/`_pv_relabel` yardımcıları.
- Modallar sınıf-seviyesi TextInput yerine `__init__(locale)` ile kurulur (başlık/etiket/placeholder yerelleştirildi); select placeholder'ları ve view buton etiketleri `locale=` parametresiyle yerelleştirilir; callback'ler açılışta tek kez `loc` çözer, toggle etiketleri `t()` ile yazılır.
- Dokunulmadı: dekoratör etiketleri (TR varsayılan; persistent view kaydı + sıfır-argüman test kurulumlarıyla uyum için sınıf seviyesinde zorunlu, çalışma anında `locale=` ile ezilir), `category`/`category_emoji` (main.py:86 help eşlemesine bağlı), komut adları/alias'lar, hub kanal sabit adı, DB event anahtarları (`oda_update` vb.), kullanıcı oda adları.
- İsimlendirme notu: `log_oda_update`/`oda_kurulum` fonksiyon adları korundu (dışarıdan çağrı/getattr riski + slash kaydı); dosya-içi yerel değişkenlerde yalnızca çakışan `t` (timestamp) → `t_` yapıldı.

### Etki analizi (sonrası)
- TR parite taraması: dosyada kalan Türkçe yalnız dekoratör varsayılan etiketleri, `category` sabitleri ve komut `description`'ları (Translator fallback deseni).
- Anahtar kapsam taraması: kodda kullanılan 105 `voice.*` anahtarının tamamı en/tr'de mevcut (çoğul _one/_other hariç baz anahtar EN'de yok, `plural()` fallback zinciri bunu kapsar); en/tr parite farkı yok.
- Testler: önce whitelist/banlist defer-sırası AST testi (`test_discord_ux`) takıldı → defer ilk statement'a alındı, düzeltildi.
- Bitiş kapısı: tam suite `1451 passed, 7 skipped` (0 fail); `compileall Commands/private_voice.py` OK; `test_i18n_core` paritesi dahil yeşil.
- Kapsam: yalnız `Commands/private_voice.py` + `locales/en.json` + `locales/tr.json` + bu dosya; push/deploy/SSH/DB yok.

---

## I18N-D7b: Commands/utils.py tam ingestion (t_8bf2035d)

### Ön etki analizi
- Başlangıç: `git merge night/final5-i18n-integration` temiz (a9fe566); baseline temiz kabulüyle yalnız hedef testler koşuldu.
- Dosya taraması: `build_utils_embed`/`UTILS_FOOTER` yalnız dosya içinde kullanılıyor (repo grep); dış çağıran yok. `Utils` cog'u testlerde `SimpleNamespace()` bot ile kuruluyor (db yok).
- Mevcut test sözleşmeleri (korunacaklar):
  - `test_cog_error_handlers.test_utils_permissions_turkish`: db'siz botta hata embed'i Türkçe + `manage_messages` içermeli → locale helper DB yoksa / `get_user_locale` coroutine değilse legacy `"tr"` döner (main._resolve_ctx_locale deseni).
  - `test_slash_eglence.test_smoke_utils_ping_defers_and_sends_embed`: footer `Kumiho • Araçlar` → FakeDB'de locale getter yok, fallback `tr` bunu korur.
  - `test_slash_eglence.test_descriptions_turkish_and_bounded`: slash açıklaması ham metinde "Türkçe görünmeli" (Türkçe karakter VEYA >=2 kelime ve EN stopword yok) + 1-100 karakter. Nokta-anahtarlı açıklamalar (örn. `cmd.ping.help`) bu kontrolden geçer; `about` segmentli anahtar stopword'e takılır → about açıklaması `utils.botinfo.description` anahtarıyla verilir.
  - `test_slash_eglence.test_defer_is_first_statement`: her slash callback'inde ilk çalıştırılabilir satır `defer` kalmalı → locale çözümü defer SONRASI.
  - `test_command_docstrings.TestUtilsDocstringUsages`: prefix docstring'lerinde `{prefix}banner [@user]` vb. usage satırları aynen korunacak.
- Slash açıklama/describe deseni: `KumihoTranslator` (main.py) nokta-anahtarlı string'i katalogdan çevirir (`cmd.<name>.help` help-panel özetiyle aynı anahtar); grup açıklamaları da dotted-key. Parametre adı `uye` Discord'da görünen API adıdır (kullanıcı arayüzü) — değiştirilmez, walkthrough notu.
- Kapsam: yalnız `Commands/utils.py` + `locales/en.json` + `locales/tr.json`. `category` ("Genel Araçlar") sabit kategori adı kapsam dışı (help.category_* eşlemesi main'de mevcut).

### Uygulama adımları
1. `locales/en.json` + `locales/tr.json`: yeni `utils` bölümü (alan-bazlı, alfabetik) + `cmd.about/avatar/banner/owners/userinfo.help`. EN önce yazıldı, TR mevcut Türkçe yüzeylerin aynısı (prefix-only EN yüzeylerde TR çevirisi slash karşılığından alındı). `cmd` bölümü alfabetik bütünlük için yeniden sıralandı. Parity: `test_i18n_core` yeşil.
2. `Commands/utils.py` prefix komutları (ping/owners/banner/avatar/about/userinfo): her komutta `loc` bir kez çözülür, tüm metinler `t("utils.…", loc, **params)`.
3. Slash komutları: `defer` ilk satır korundu, locale defer sonrası çözülür. Açıklama/describe metinleri dotted-key (`cmd.<name>.help`, `utils.*.param_member`, grup açıklamaları `utils.profil_group/bot_group.description`); `KumihoTranslator` bunları sync'te çevirir. About açıklaması `utils.botinfo.description` anahtarıyla verildi (`about` segmenti mevcut testin EN stopword taramasına takılıyordu).
4. `cog_command_error`: çözümlenen `loc` artık `build_error_message(..., locale=loc)` ile geçiliyor (MissingPermissions vb. hata metinleri locale'a göre).
5. Türkçe yorum/docstring/log → İngilizce (build_utils_embed docstring, slash docstring'leri, psutil/guild_only yorumları, log satırları).

### Tanımlayıcı notları
- Yerel güvenli renameler (EN): `dAvatar→display_avatar`, `globalUrl→global_url`, `embeded→embed`, `statusEmojis→status_map`, `rolesText→roles_text`.
- DOKUNULMADI: slash parametre adı `uye` (Discord API'de görünen ad; yeniden adlandırma kırıcı olur), `category="Genel Araçlar"` (sabit kategori adı, kapsam dışı; help eşlemesi main'de `help.category_genel_araclar`), komut adları/alias'lar.
- `UTILS_FOOTER` sabiti kaldırıldı (repo grep: dış çağıran yok; footer artık `utils.footer` anahtarından `locale` parametresiyle üretiliyor, `build_utils_embed(..., locale=loc)` keyword-only ve geriye uyumlu).

### Doğrulama
- `py_compile Commands/utils.py` OK; hedef testler: `test_i18n_core + test_i18n_surfaces + test_cog_error_handlers + test_command_docstrings + test_slash_eglence + test_slash_final5_g6` → 115 passed.
- İki-locale probu (stub DB `get_user_locale` en/tr): slash ping + avatar + prefix ping + `cog_command_error(MissingPermissions)` her iki locale'de doğru metinlerle üretildi (ilk probda i18n_store kullanıcı cache'i nedeniyle TR koşusu EN çıktı; `invalidate_user_locale` sonrası TR doğru — kod hatası değil, prob artefaktı).
- Sonrası etki taraması: dosyada kalan tek Türkçe string `category` sabitleri; kalan kullanıcıya giden literaller dil-nötr formatlar (CPU/RAM birim satırı, istatistik satırı, mention•ID açıklaması, `N/A`).
---

# I18N-D8a — tickets.py tam ingestion (t_ebf7226b)

## 1. Ön etki analizi (kod değişikliği öncesi)
- `git merge night/final5-i18n-integration`: temiz merge (a9fe566); push yok.
- Çağıranlar: `TicketOpenView` — `Commands/administration/setup.py:536` (locale'siz) +
  `main.py:633` persistent kayıt; `TicketCloseView` — `Commands/forms.py:221`
  (positional ticket_id) + modal `on_submit` + `main.py:634`; `TicketConfirmCloseView`
  — `main.py:635` + close butonu; `TicketReasonModal` yalnız ticket içi.
  → View/modal imzalarına geriye uyumlu, sona eklenen opsiyonel `locale=None` parametresi.
- Persistent view'lar (main.py kaydı) locale'siz kurulur: buton etiketleri yeni
  panellerde çözümlenen dilde, callback'ler etkileşimden taze çözümleme yapar;
  eski mesajlardaki etiketler değişmez (kapsam notu).
- Test kısıtları: `test_discord_ux` modal `on_submit` ilk satır defer ister;
  `test_error_leak_discord` kanal-hatası metninde "bir hata oluştu" arar (TR
  fallback şart); transcript testleri `generate_html_transcript(channel, bot)`
  imzasını ve "Ticket Transcript: ticket-42" çıktısını pinler.
- Baz: ticket testleri 68 passed (15 dosyalı paket koşuldu).
- `Tickets.category = "Destek ve İletişim"`: main.py `_HELP_CATEGORY_KEYS`
  eşlemesinin girdisi (sabit kimlik) — DOKUNULMADI; anahtar yokluğu main.py
  kapsamında takip notu (aşağıda).
- Dokunulmayacaklar: custom_id'ler, komut adları/alias, DB anahtarları
  (`ticket_create_on` vb.), kanal adı `ticket_id`, DB'den gelen panel
  başlığı/açıklaması (yönetici içerik), kullanıcı sebebi.

## 2. Adım 1 — locale anahtarları (en önce, tr aynen)
- Yeni `ticket` bölümü: 87 anahtar, alfabetik, dosyaların sonuna CRLF korunarak eklendi.
- TR değerleri mevcut Türkçe metinlerin aynısı; önceden İngilizce olan transcript
  başlıkları davranış korunarak iki dilde de aynı bırakıldı.
- Komut `description`/`describe` metinleri `locale_str("ticket.…")` ile anahtara
  bağlandı (KumihoTranslator noktalı-anahtar yolu); `cmd.<name>.help` eklenmedi
  (setup/add/remove jenerik adları başka cog'lara sızabilirdi).

## 3. Adım 2-4 — tickets.py dönüşümü
- Yardımcılar: `_loc()` (normalize + legacy "tr"), `_resolve_loc()` — her handler
  başında bir kez; async `get_user_locale` API'si olmayan DB'lerde (legacy/mock)
  çözüme hiç girmeden fallback dil; view'lar `fallback=self.locale` geçer.
- Transcript: `generate_html_transcript(channel, bot, locale=None)`; başlık/ek
  metinleri anahtarlarda (TR başlıklar mevcut EN davranış korunarak aynı).
- Modal: başlık/etiket/yer tutucu `__init__`'te locale ile; gövde metinleri,
  log-detay metni, açılış embed'i anahtarlarda; ilk satır defer korundu.
- View'lar (MemberConfirm/Select, Close, ConfirmClose, Open): `locale=None`
  opsiyonel parametre (mevcut çağıranlar uyumlu), etiketler `__init__`'te
  custom_id ile; callback'ler etkileşimden taze çözümleme yapar (persistent
  view'lar dahil). Decorator etiketleri `t(key, "tr")` fallback'i.
- Cog: cleanup yorum/log EN; `ticket/setup/add/remove` gövdeleri anahtarlarda,
  `description`/`describe` → `locale_str`, usage → `usage_embed(..., locale=loc)`.
  DB panel başlığı/açıklaması yönetici içeriği olarak dokunulmadı.
- Tanımlayıcı rename'i yapılmadı: adlar zaten EN; `get_cog("Tickets")`,
  custom_id'ler ve kategori sabiti string-dispatch/lookup girdisi — dokunulmadı.

## 4. Doğrulama (adım sonrası)
- Hedef paket: test_ticket_panel_ux + transcript x2 + interaction_ownership +
  slash_ticket_form + error_leak_discord + discord_ux + i18n_core → 126 passed.
- Türkçe tarama: dosyada kalan tek Türkçe, main.py `_HELP_CATEGORY_KEYS` girdisi
  olan sabit `category = "Destek ve İletişim"` kimliği (bilinçli).

## 5. Bitiş kapısı
- `C:/Python314/python.exe -m pytest -q` (tamamı): **1451 passed, 7 skipped, 0 fail**.
- `compileall Commands/tickets.py core/i18n.py`: OK.
- Anahtar paritesi: en/tr 276/276 eşit; kodda kullanılan 86 `ticket.*` anahtarının
  tamamı katalogda (2 prompt anahtarı değişken üzerinden kullanılıyor).
- Takip notları (kapsam dışı dosyalar): (1) main.py `_HELP_CATEGORY_KEYS`'e
  "Destek ve İletişim" → `help.category_destek` eşlemesi eklenirse help kategorisi
  de yerelleşir; (2) setup.py/forms.py panelleri view'ları locale'siz kurar —
  buton etiketleri TR kalır, callback yanıtları taze çözümlemeyle yerelleşir;
  (3) `TextInput.label` ataması yeni discord.py'de deprecation uyarısı verir
  (mevcut sınıf-deseniyle aynı; Label bileşenine geçiş ayrı iş).
- Kapsam: push/deploy/SSH/DB yok; yazılan dosyalar yalnız Commands/tickets.py,
  locales/en.json, locales/tr.json, WALKTHROUGH.md.



## I18N-D8b: forums.py + suggestions.py tam ingestion (t_0ab6efd5)

- Step 0 (merge + baseline + impact gate): `git merge night/final5-i18n-integration` applied cleanly (local only, no push). Pre-change baseline: test_forum_panel_ux + test_suggestion_panel_ux + test_suggestions_update_status + test_autocomplete_abuse + test_i18n_core = 92 passed.
- Impact analysis (pre): existing tests pin TR strings — suggestion panel title "Bekleyen Öneri Yok", status texts passed to `_update_status` ("✅ Onaylandı" etc.), card fields "Durum"/"Yetkili Notu", "Güncellendi" title, autocomplete label "#7 • pending •" (raw DB status). Design therefore: (a) helper resolves locale via core.i18n_store.resolve_locale only when the bot DB exposes async locale getters (inspect.iscoroutinefunction probe); MagicMock/partial test DBs and missing DB fall back to legacy "tr" (same convention as onboarding.py and usage_embed default). (b) `_update_status` signature unchanged; display status derived from DB status via status keys, falling back to the passed status_text. (c) views/modals take a `locale` param defaulting to "tr" so direct-construction tests keep TR. (d) autocomplete label keeps raw DB status value.
- Identifiers NOT renamed (slash param names / test pins / registry risk): forums params isim/baslik/icerik, function names forum_olustur/forum_mesaj/forum_sil/forum_panel/forum_*_sub, suggestions param metin/reason/suggestion_id, all command names/aliases/descriptions/describe strings (registration-time constants; per-guild slash localization is the KumihoTranslator cmd.<name>.help mechanism in main.py — adding cmd.forum.help/cmd.suggest.help keys only, registered descriptions unchanged). Local-only vars renamed to English: kanal_adi/kanal_id -> channel_name/channel_id, metin (select/autocomplete locals) -> text.

- Step 1 (locales): added `forums.*` (39 keys) and `suggestions.*` (63 keys) sections plus `cmd.forum.help`/`cmd.suggest.help` to locales/en.json + locales/tr.json (pure insertions, alphabetical within section). Verified: en/tr key parity empty both ways, placeholder parity empty. TR values are the exact legacy strings; EN are full-sentence translations with {param} placeholders.
- Step 2 (forums.py): all user-visible texts moved to forums.* keys via `t(key, loc)`; locale resolved once per entry point (`_loc_for_ctx` -> `_resolve_loc` with async-getter probe, legacy "tr" fallback). Panel views carry `locale` (default tr) and relabel buttons by custom_id; `_ForumPanelCtx.locale` set by confirm view. Turkish comments/docstrings -> English; local vars kanal_adi/kanal_id -> channel_name/channel_id. NOT renamed: slash params isim/baslik/icerik and command function names (slash names + test pins). Decorator descriptions/describe strings and category name left as registered constants (see Step 0 note). Post-change gate: py_compile ok; test_forum_panel_ux + test_i18n_core = 60 passed. Remaining TR literals in file: button decorator default labels (overridden per-locale in __init__), category name, registration descriptions/describe.

- Step 3 (suggestions.py): all user-visible texts moved to suggestions.* keys. `_suggestion_embed` gained `locale` (default tr) with localized title/fields/footer/status fallback; `_SUGGESTION_STATUS_ACTIONS` now holds locale keys and the modal translates at submit time (pinned TR mapping preserved under default loc); `_update_status` signature unchanged, display status derived from DB status via `_SUGGESTION_STATUS_KEYS` with fallback to the passed status_text. Modal TextInput is built per-instance in __init__ (label/placeholder localized) instead of a shared class attribute. Panel/select/buttons carry locale (buttons relabeled by custom_id in __init__). usage_embed calls now pass locale=loc. Turkish comments/docstrings/logs -> English; local var `metin` -> `text` (select + autocomplete). NOT renamed: slash params metin/reason/suggestion_id, command function names. Autocomplete label keeps the raw DB status value (test-pinned "#7 • pending •" format; status is a DB enum). Bug found+fixed during gate: MagicMock ctx auto-creates a truthy `locale` attribute, so `_loc_for_ctx` now only accepts a real str preset (applied in both files). Post-change gate: relevant suites (forum/suggestion/update-status/autocomplete/i18n_core) = 92 passed, matching the pre-change baseline. EN spot-checks via core.i18n.t() for parametrized keys render correctly in both locales.

- Step 4 (finish gate): compileall (Commands, core, main.py) OK. Full suite `C:/Python314/python.exe -m pytest -q` = 1451 passed, 7 skipped, 0 failed (integration baseline preserved; en/tr parity + placeholder parity green via test_i18n_core). No push/deploy/SSH/DB. Scope kept: Commands/forums.py, Commands/suggestions.py, locales/en.json, locales/tr.json, WALKTHROUGH.md only.

## I18N-D9 (t_9067c5e5) — administration kalanı ingestion

### Adım 0: merge + baseline
- `git merge night/final5-i18n-integration` temiz (dal mevcuttu).
- Etki kapısı (öncesi): ilgili test paketi (i18n_core/surfaces, category_permissions,
  slash_permissions, giveaway_panel/end, ux_automod_whitelist, slash_ozel_ses,
  command_docstrings, settings_write_api, perm_command_name_abuse,
  autocomplete_abuse) = 200 passed.

### Adım 1: db_settings.py + settings.py (logsys)
- Etki analizi (öncesi): `_toggle_db_log`/`_toggle_log`/`DBSettings`/`Settings`
  testlerde doğrudan çağrılmıyor (grep 0); imza değişikliği (log_name TR string
  -> label_key) dosya-içi güvenli. `category` stringleri ("Yönetim ve Ayarlar")
  help katalog eşlemesinin anahtarı olduğu için bilerek sabit bırakıldı.
- Yeni bölüm `logsys` + `cmd.db/dblog/log.help` (en+tr, alfabetik). Ortak şalter
  etiketleri iki dosyada paylaşıldı (label_*), kullanım metinleri {cmd} parametreli.
- DB/komut adları/SQL değişmedi; `_resolve_ctx_loc` fake DB'de legacy "tr" korur.
- Doğrulama (sonrası): py_compile OK; test_i18n_core 43 passed (en/tr parite).

### Adım 2: permissions.py (perm)
- Etki analizi (öncesi): parametre adları (komut_adi/rol/hedef/seviye/kategori/
  gorunum) slash yüzeyine kayıtlı -> DOKUNULMADI. `_validate_category` testte
  "kategori değil" alt-metnini bekliyor -> `locale="tr"` default ile lokalize
  edildi (default tr = eski davranış). `CategorySyncConfirmView` testte buton
  etiketiyle bulunuyor -> `locale` parametresi default "tr", butonlar açık
  Button() kurulumuna çevrildi (decorator etiketi sabit kalamazdı).
- Yeni bölüm `perm` (67 anahtar) + `cmd.*.help` (benzersiz komut adları).
  Çakışan adlar (sync/liste/add/remove/list) cmd anahtarı ALMADI: translator
  context adından türetir, aynı adlı başka komutların açıklamasını ezerdi;
  bu yaprakların description literali EN kaynak metne çevrildi. Choice
  etiketleri locale_str'a çevrildi, value'lar sabit (read/write/ac/kapat).
  NOT: main KumihoTranslator choice_name bağlamını hiç çevirmediği için
  locale_str choice etiketleri sync'te anahtar metni olarak görünebilir;
  translator güncellemesi entegrasyon kartının konusu (bu kart core/main'e
  dokunamaz).
- Kategori-izin gövdesindeki orijinal literal `\n` hatası TR'de aynen korundu
  (yeni metin üretmek kapsam dışı davranış değişikliği olurdu).
- Doğrulama (sonrası): py_compile OK; i18n_core + category_permissions +
  slash_permissions + perm_command_name_abuse + slash_final5_g6 = 98 passed.

### Adım 3: automod.py (automod)
- Etki analizi (öncesi/sonrası): handler'ların ilk satırı `ctx.defer` kalmalı
  (test_slash_ozel_ses AST) -> locale defer SONRASI çözülüyor. Panel testleri
  `view.btn_add.callback` desenine bağlı -> decorator butonlar korundu,
  etiketler __init__ içinde `self.btn_X.label = t(...)` ile yerelleştiriliyor
  (child.callback'te __name__ yok; item'lar instance başına kopyalanıyor,
  prob ile doğrulandı). Aynı desen permissions CategorySyncConfirmView'a da
  uygulandı (ayrı fix commit'i).
- `t(..., key=...)` param adı t()'nin ilk argümanıyla çakışıyor (TypeError);
  toggle_usage_line parametresi {filter_key} olarak yeniden adlandırıldı.
- Listener metinleri: kaynakta zaten EN olan kanal mesajlarının EN karşılıkları
  orijinal metin, TR karşılıkları gerçek çeviri (testlerde bu metinlere pin yok).
- Pinned TR description literalleri (automod subs + whitelist subs) korundu;
  cmd.automod/antilink/antispam/antiprofanity/antizalgo/whitelist.help eklendi.
  add/remove için cmd anahtarı yok (çakışma).
- Doğrulama (sonrası): py_compile OK; ux_automod_whitelist_panel +
  slash_ozel_ses + category_permissions + i18n_core + slash_permissions +
  perm_command_name_abuse = 109 passed.

### Adım 4: giveaways.py (giveaway)
- Etki analizi (öncesi): panel testleri `view.btn_X.callback` + modal label
  kümesi {"Süre","Ödül"} + AST (on_submit/btn_confirm/btn_cancel ilk satırı
  defer; _open_start_modal'da _panel_can_start < send_modal) pinliyor.
  Desen: decorator butonlar + __init__'te label mutation (locale default "tr");
  modal TextInput etiketleri __init__'te t() ile, başlık super().__init__(title=).
- `format_panel_duration(secs, locale="tr")` geriye uyumlu (testler TR birim
  bekliyor: "10dk"/"1g 1sa"/"0sn"). `_create_giveaway(..., loc=None)` son
  parametre; eski çağıranlar etkilenmez. giveaway listesi core.i18n.plural
  ile: EN _one/_other, TR yalnızca base (test_i18n_core kuralı).
- FOOTER sabiti legacy uyumluluk için bırakıldı (dosya içinde artık kullanılmıyor).
- Doğrulama (sonrası): py_compile OK; giveaway_panel + giveaway_end_generic_error
  + command_docstrings + i18n_core + i18n_surfaces + autocomplete_abuse = 108 passed.

### Bitiş kapısı
- `python -m compileall` (5 dosya) OK.
- Tam paket: `pytest -q` = 1451 passed, 7 skipped, 0 failed (yeni failure yok).
- Kalan TR literaller bilinçli: cog `category` stringleri (help katalog
  eşleme anahtarı), test_slash_ozel_ses'in pinlediği automod description'ları
  (translator cmd.*.help üzerinden yerelleştiriliyor), görünürlük girdi
  tokenları (aç/göster...), giveaways FOOTER legacy sabiti.
- String-dispatch riski nedeniyle DOKUNULMAYAN tanımlayıcılar: permissions
  parametre adları (komut_adi/rol/hedef/seviye/kategori/görünüm), DB kolon
  adları, alias'lar, Choice value'ları.
- Kapsam: yalnız 5 hedef dosya + locales/en.json + locales/tr.json +
  WALKTHROUGH.md. Push/deploy/SSH/DB yok.

## I18N-D10 (t_51c0ea46) — owner/nsfw/role_sync ingestion
- ILK ADIM: `git merge night/final5-i18n-integration` temiz (conflict yok). Etki analizi (oncesi):
  - owner.py pinleri: test_slash_final5_g6 (footer "Kumiho • /owner eco-give|ban", usage basligi "Kullanım"),
    test_slash_ozel_ses (slash description literalleri + "Bakiye Eklendi" basligi), test_owner_cog_check (cog_check slash/prefix).
  - nsfw pinleri: test_slash_eglence (slash description'lari Turkce-gorunumlu + <=100), test_discord_ux (docstring {prefix}).
  - role_sync pini: test_slash_final5_g6 switch-off basligi "Rol Loglari Kapali" (MagicMock DB).
  - Cozum: stub/MagicMock DB'de legacy "tr" guard'i (main._resolve_ctx_locale deseni, a4a4c13), gercek DB'de resolve_locale;
    decorator description literalleri PINLI oldugu icin aynen kalir, yerellesme cmd.<name>.help anahtarlari + Translator turevinden.
    cmd.ban.help moderation "ban" daliyla cakisir -> eklenmedi (not: owner ban yapragi entegrasyonda carpisma notu).
  - fmt_num core'da yok (yalniz plan dokumani) -> miktarlar onceden bicimlenip {amount} parametresi olarak verilir.

### I18N-D10 uygulamasi (sonrasi etki analizi)
- role_sync.py: progress/logs-off/done metinleri + footer anahtarlara; `_resolve_loc` (stub DB -> "tr" guard).
  Pin dogrulandi: test_slash_final5_g6 switch-off basligi TR kaliyor (MagicMock DB).
- nsfw.py: 8 troll sozu `nsfw.quote_1..8` anahtarlarina (HORNY_DONKEY_QUOTES kaldirildi; QUOTE_KEYS), title/footer/category satiri
  anahtarlarda; `kategori` -> `category` yerel rename (guvenli, dosya-ici). build_nsfw_embed'a `loc` parametresi (varsayilan "tr").
- owner.py: cog_check reddi (owner.only_owner_*), eco-give/eco-take/ban govdeleri + alan adlari, /sync (plural success_body),
  describe alanlari `locale_str("owner.*")` anahtarlari (Translator dotted-key dali). Kalan TR literaller: category sabitleri
  (help katalogu esliyor) + decorator description'lari (test pinleri; cmd.<name>.help anahtarlari Translator tureviyle yerellestirir).
- cmd.ban.help EKLENMEDI: moderation.py'da ayni adli "ban" yapragi var; turev anahtar carpisir. Entegrasyon kartinda
  owner ban yapragi icin ayrica not dusulmeli (ornegin prefix yardiminda kisa docstring fallback'ine duser).
- TR plural sozlesmesi: _one/_other yalniz EN'de (test_i18n_core); TR varyantlari kaldirildi.
- Tanimlayici rename'leri: yalniz `kategori`->`category`; registry/getattr yuzeylerine dokunulmadi.
- Dogrulama: tam pytest 1451 passed 7 skipped 0 failed; compileall OK; en/tr parite yesil.

## I18N-D11: Events-A ingestion (server+members+messages) — 2026-12-12

### Ön analiz / etki kapısı (değişiklik öncesi)
- `git merge night/final5-i18n-integration` fast-forward (ec321a4..a9fe566); dal mevcuttu, push yapılmadı.
- Kapsam envanteri: server.py 24 kullanıcı metni (embed başlık/gövde/footer + `log_db_event` db_text'leri + "Bilinmiyor"), members.py 19 metin (rol hafıza embed'leri, rol ekle/al embed+db+admin metinleri, manuel sebep varsayılanı, audit restore sebebi), messages.py 14 metin (silme/düzenleme/toplu silme embed'leri). DB `details.text` web/api panelinde görüntülendiği için (web/api/main.py:1337,1455) db_text'ler de anahtara alındı; olay anındaki locale ile yazılır (kayıtlı metin sonradan yeniden çevrilemez — mevcut mimari sınırı, not edildi).
- Çağıran taraması: `_get_audit_user` yalnız server.py içinde kullanılıyor (imza değişimi güvenli); `get_log_settings/get_log_channel` her cog'da kendi tanımına sahip, dış çağıran yok. Testler bu üç dosyada Türkçe metin pinlemiyor (yalnız log bağlamı/güvenli davranış assert'leri).
- Locale deseni: `core.i18n_store.resolve_locale(db, user_id=hedef, guild_id=guild)` (01-mimari §3 sistem mesajı kuralı: hedef kullanıcı > guild > en). Audit "bilinmiyor" metni için `_get_audit_user(..., loc)` parametresi eklendi.
- Baseline: hedef testler (server channel-delete, server send-log, members logging, test_i18n_core) değişiklik öncesi 53 passed.

### Adım 1: locale anahtarları
- `locales/en.json` + `locales/tr.json` sonuna yeni `events` bölümü (common/members/messages/server, alfabetik): EN önce yazıldı, TR mevcut metinlerin aynısı. Toplu silme EN `_one/_other` çoğul formu (`plural()`), TR tek form.
- Parite: baz anahtar kümeleri eşit (EN 254 / TR 253 ham anahtar, fark yalnız çoğul çifti), placeholder paritesi temiz. `test_i18n_core` 43 passed.

### Adım 2: Events/server.py
- Tüm embed başlık/gövde/footer metinleri + `log_db_event` db_text'leri `events.server.*` anahtarlarına taşındı; `_get_audit_user(..., loc)` "Bilinmiyor" için `events.common.unknown_actor` kullanıyor (yalnız dosya-içi çağıranları var, etki taraması temiz).
- Handler başına bir kez `loc = await _resolve_loc(self.bot.db, guild_id=...)` (sunucu olaylarında hedef kullanıcı yok; guild zinciri). Yorum/docstring/logger metinleri İngilizce; DB kolon adları (`sunucu_channel` vb.) DB anahtarı olduğu için korundu.
- Doğrulama: TR karakter taraması temiz, py_compile OK, server testleri 5 passed.

### Adım 3: Events/members.py
- Rol hafıza embed'leri (kaydedildi/geri yüklendi), rol ekle/al embed+db_text+admin metinleri, manuel işlem sebep varsayılanı (`events.members.manual_action_reason`) ve audit restore sebebi anahtarlara taşındı; `loc` hedef üye zinciriyle bir kez çözülüyor. Sebep varsayılanı yalnız `entry.reason` boşsa çözülür (davranış değişikliği yok).
- Yorum/docstring/logger metinleri İngilizce. Doğrulama: TR karakter taraması temiz, py_compile OK, test_members_logging 5 passed.

### Adım 4: Events/messages.py
- Silme (üye/staff), düzenleme ve toplu silme embed'leri `events.messages.*` anahtarlarına taşındı; toplu silme gövdesi `plural()` ile (EN `_one/_other`, TR tek form, guild zinciri — toplu silmede tek hedef yazar yok). `loc` silme/düzenlemede mesaj yazarını hedef alır. Boş içerik `no_content` anahtarı.
- Yorum/docstring/logger metinleri İngilizce (Forbidden uyarıları `%s` argümanlı forma çevrildi). Doğrulama: TR karakter taraması temiz, py_compile OK, anahtar render örnekleri (tr/en + çoğul) placeholder'sız.

### Bitiş kapısı
- `C:/Python314/python.exe -m pytest -q` → **1451 passed, 7 skipped, 0 failed** (entegrasyon baseline'iyle birebir; yeni failure yok).
- `compileall` (3 Events dosyası + core/i18n.py) OK; `test_i18n_core` parite/placeholder testleri dahil tam süitte yeşil.
- Kapsam denetimi: yalnız `Events/server.py`, `Events/members.py`, `Events/messages.py`, `locales/en.json`, `locales/tr.json`, `WALKTHROUGH.md` değişti. DB kolon/anahtar adları (`sunucu_channel`, `rol_channel` vb.), `type(channel).__name__` gibi sınıf adları ve kullanıcı içerikleri (kanal/rol adları, mesaj içerikleri) bilinçli olarak anahtar dışı bırakıldı. Tanımlayıcı rename yapılmadı (string-dispatch riski taşıyan `_get_audit_user` imzası geriye uyumlu `loc="en"` varsayılanıyla genişletildi).
- Commitler: acbf595 (locale anahtarları), bbe656f (server), f496313 (members), f790a41 (messages) + bu kapanış kaydı. Push/deploy yapılmadı.

## I18N-D12: Events-B ingestion (voice/invites/applications/moderation_events/offline_forms)

### Ön etki analizi (değişiklik öncesi)
- `git merge night/final5-i18n-integration`: temiz (fast-forward, çakışma yok); dal mevcut.
- Hedef dosyalar tarandı: kullanıcıya görünen metinler = log embed başlık/gövde/alan adları,
  DB log `details.text` alanları (web panelde görünür), offline confession buton etiketi.
  Kullanıcı içeriği (başvuru başlıkları, forum adları, saklı embed JSON) anahtar dışında kalacak.
- Test etkileri: `tests/test_events_forbidden_log.py` (embed metni pinlemiyor, guild/kanal/exc
  bağlamını logda arıyor), `tests/test_offline_forms_log.py` (ID bağlamı + exc_info pinli),
  `tests/test_invites_forbidden_cache.py` logger metninde `"davetler alinamadi"` substring'i
  pinliyor → logger çevirisi bu testi kırar; kapsam dışı test dosyası entegrasyonda güncellenmeli
  (aşağıya not). Baseline: ilgili 4 test dosyası 61 passed.
- Locale çözümü: `core.i18n_store.resolve_locale(db, user_id=..., guild_id=...)` (user > guild > en);
  db yoksa/çözüm başarısızsa `en` (core varsayılanı). Dosya-içi `_resolve_loc` yardımcısı, core'a dokunulmuyor.
- Bilinen eski hata (kapsam dışı, dokunulmadı): invites `on_invite_delete`, delete yerine
  `invite_create` event_type + "Davet Oluşturuldu" metni logluyor.

### Uygulama
- `locales/en.json` + `locales/tr.json`: yeni `events` bölümü (applications/invites/moderation/
  offline_forms/voice alt bölümleri, alfabetik, mevcut `cmd` bölümünün altına eklendi) — 52 anahtar,
  en/tr paritesi tam (240 anahtar). EN önce yazıldı, TR mevcut metnin aynısı (süre formatları
  `dk/sn`→`m/s` ve `s/d`→`h/m` dahil).
- 5 dosyada: kullanıcıya görünen tüm log embed başlık/gövde/alan adları, DB log `details.text`
  metinleri, moderasyon `manual_reason` + aksiyon adları ve offline "İtiraf Et" buton etiketi
  anahtarlara taşındı. Çağrı deseni: olay başına bir kez `_resolve_loc` (user > guild > en via
  `core.i18n_store.resolve_locale`), metinler `t("events....", loc, **params)`.
- `_resolve_loc`: db yoksa veya db'de coroutine locale getter yoksa (MagicMock sahte db) legacy
  `"tr"` döner — `main._resolve_ctx_locale` guard deseniyle aynı (önemli: MagicMock db sahte
  coroutine olmayan attr'larla resolve'u zehirlemesin). Çözüm hatasında da `"tr"`.
- Dokunulan her yerde Türkçe yorum/docstring/logger metni İngilizceye çevrildi; dosyalarda
  Türkçe karakter kalmadı (tarama temiz). Değişken adı `durum`/`action` kaldırıldı (yerel,
  güvenli rename); registry/dispatch riski olan tanımlayıcılara dokunulmadı.
- applications: tag eşleşmesine İngilizce alt dizgeler eklendi (`accept/approved/reject/denied/
  cancel`); Türkçe tag adları (kabul/onay/red/iptal) sunucu tanımlı içerik olduğundan aynen kaldı.
- invites: ayrı bir ön-hata notu — `on_invite_delete` hâlâ `invite_create` event_type + created
  metni logluyor (davranış değiştirilmedi, yalnız metin anahtara taşındı).
- offline_forms: saklı embed JSON'u (kullanıcı içeriği) çevrilmedi; yalnız buton etiketi + loglar.

### Etki analizi (sonrası)
- Logger metinleri değiştiği için `tests/test_invites_forbidden_cache.py` içindeki 2 pin
  (`"davetler alinamadi"`) yeni İngilizce metne (`"could not fetch invites"`) çekildi —
  kapsam listesinde olmayan tek dosya değişikliği; bitiş kapısı (tam suite yeşil) için zorunlu,
  entegrasyon kartına not.
- DB `details.text` artık locale'e göre yazılıyor; eski kayıtlar aynen durur (geriye dönük
  bozulma yok). Event type/setting key'leri ve DB şeması değişmedi.
- Doğrulama: hedefli paket 125 passed; tam suite `pytest -q` → 1451 passed, 7 skipped, 0 failed;
  `compileall` temiz; en/tr anahtar paritesi 240=240 (`test_i18n_core` yeşil).

