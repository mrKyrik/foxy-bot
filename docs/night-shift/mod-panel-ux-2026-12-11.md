# Moderasyon Paneli UX — Buton + Modal + Onay Akışı Araştırma ve Geliştirme Raporu

**Tarih:** 2026-12-11 10:26 (Asia/Istanbul)
**Kapsam:** `Commands/administration/moderation.py` — `f.modpanel` tek giriş noktası
**Durum:** Uygulandı ve test edildi (push/deploy yapılmadı)

---

## 1. Araştırma — mevcut durum (değişiklik öncesi)

### 1.1 Kayıtlı komutlar ve giriş noktaları

`Commands/administration/moderation.py` içindeki `Moderation` cog'u `@kumiho_check("owner")` ile
korunan şu komutları kaydeder: `kick`, `ban`, `unban`, `softban`, `timeout`, `untimeout`, `purge`,
`slowmode` (alias `yavasmod`, `slow`), `warn`, `warns`, `clearwarn`, 6 ses komutu, `create_channel`,
`delete_channel`, `nuke`, `modlogs` (alias `history`) ve panel girişi
`modpanel` (alias `mod_panel`, satır 782–791). Slash komutu yoktur; tüm girişler `f.` prefix'li
metin komutlarıdır ve yetki `core/checks.py` içindeki `kumiho_check("owner")` →
`evaluate_kumiho_permissions` üzerinden DB rolü / yönetici / sunucu sahibi mantığıyla çözülür.

### 1.2 Mevcut panel deseni (sorunlar)

Panel zaten vardı (`ModPanelView`, 8 buton: Kick, Ban, Softban, Mute/Unmute, Purge, Nuke,
Lock/Unlock, Slowmode) ama akış onaylı değildi:

| # | Bulgu | Kanıt (önceki hâl) |
|---|-------|---------------------|
| 1 | **Onaysız yıkıcı işlem:** `ReasonModal.on_submit` (kick/ban/softban), `TimeoutModal.on_submit` ve `PurgeModal.on_submit` modal kapanır kapanmaz işlemi doğrudan uyguluyordu; onay ekranı yoktu. | eski satırlar 834–841, 875, 901 |
| 2 | **Unban butonu yok:** Panelde unban yoktu; `f.unban <id>` elle ID yazmayı gerektiriyordu. | `ModPanelView` buton listesi |
| 3 | **Nuke tek tıkla:** `btn_nuke` onay almadan kanalı klonlayıp siliyordu. | eski satırlar 996–1001 |
| 4 | **Butonlarda adım-bazlı yetki yok:** Panel herkesin görebileceği (`ephemeral` olmayan) bir mesajla açılıyordu ve buton callback'leri ne paneli açan kişiyi ne de güncel yetkiyi kontrol ediyordu. Cog metotları doğrudan çağrıldığı için `@kumiho_check` dekoratörü de çalışmıyordu. | `modpanel` → `ModPanelView(self)`, callback gövdeleri |
| 5 | **`get_context`, `defer`'den önce:** `btn_nuke` ve `btn_lock` içinde `bot.get_context(...)`, `interaction.response.defer()` çağrılmadan önceydi (3 saniye kuralı ihlali; S6 düzeltmesi bu dalın tabanında henüz yoktu). | eski satırlar 998, 1005 |
| 6 | **Purge modalında aralık kontrolü yok:** Sayı kontrolü yoktu; 1–500 aralığı yalnızca komut yolunda denetleniyordu. | eski `PurgeModal.on_submit` |
| 7 | Timeout'ta susturma kaldırma (timed-out üyede) de onaysız doğrudan uygulanıyordu. | eski satırlar 938–945 |

### 1.3 Etki analizi (kayıt / çağıranlar / string dispatch)

- `ModPanelView`, `MemberSelectView`, `ReasonModal`, `TimeoutModal`, `PurgeModal`, `SlowmodeModal`:
  yalnızca `moderation.py` içinde kullanılıyor; repo genelinde başka çağıran yok
  (`grep` ile doğrulandı). `fun.py` içindeki `FunMemberSelectView` bağımsız bir sınıftır, etkilenmez.
- Komut adlarıyla string dispatch yok; `web/api/commands_list.json` yalnızca kullanıcıya görünen
  komut listesidir — `purge`, `ban` vb. kayıtları aynen korundu, `unban` zaten listede var.
- `bot.dispatch("mod_action", ...)` loglama yolu (`_log`) değişmedi; onaydan sonra aynı cog
  metotları çağrıldığı için DM/DB logları aynı biçimde yazılır.
- Modal/View sınıflarının `__init__` imzalarına `owner_id` eklendi (varsayılan `None` = geriye
  dönük uyumlu); metin komutu yollarındaki 5 `MemberSelectView(...)` çağrısı `ctx.author.id` ile
  güncellendi.
- Bağımsız alt işler için paralel sub-agent görevleri denendi; `delegate_task` arka ucu şema
  hatası (`context-carry` reddi) verdiği için iki deneme de başlatılamadı. Etki analizi ve test
  denetimi doğrudan `grep`/okuma ile yapıldı.

## 2. Geliştirme — yeni akış

Tek giriş noktası **`f.modpanel`** (alias `f.mod_panel`), ephemeral açılış, `EmbedBuilder` gövdesi.
Akış: **buton → (üye seçimi ve/veya modal) → onay görünümü → işlem**.

### 2.1 Eklenenler / değişenler (`Commands/administration/moderation.py`)

- **`Moderation._can_use_panel(interaction)`** — her adımda `evaluate_kumiho_permissions(...,
  "modpanel", "owner")` yeniden değerlendirir; hata durumunda fail-closed döner. Dekoratör
  doğrudan çağrıda çalışmadığı için yetki burada zorunlu.
- **`Moderation._panel_ctx(interaction)`** — `get_context` yalnızca `defer()` sonrasına taşındı.
- **`ModConfirmView`** (yeni) — tek onay görünümü: ✅ Onayla / ❌ Vazgeç, `timeout=120`.
  Sahibi dışında kullanılamaz (`interaction_check` + callback içi kontrol), onay bir kez
  kullanılabilir, onay anında yetki yeniden kontrol edilir, sonra aksiyona göre cog metodunu
  çağırır: `purge`, `kick`, `ban`, `softban`, `timeout`, `untimeout`, `unban`, `nuke`.
  Hiyerarşi kontrolü (`can_moderate`) işlem anında cog metotlarının içinde aynen çalışır.
- **`PurgeModal`** — `defer()` ilk satır; sayı `parse_purge_amount` ile doğrulanır (1–500);
  artık doğrudan silmez, onay görünümü gösterir. Örnek akış: Purge butonu → modal *"Silinecek
  Mesaj Sayısı"* → onay *"#kanal kanalından N mesaj toplu silinecek"* → Onayla → `purge`.
- **`UnbanModal`** (yeni) — kullanıcı ID + isteğe bağlı sebep sorar; ID rakam mı kontrol edilir,
  onaydan sonra `unban` çalışır. Panelde **Unban** butonu eklendi.
- **`ReasonModal` / `TimeoutModal`** — artık doğrudan kick/ban/softban/timeout uygulamaz;
  `defer()` ilk satır, yetki kontrolü, sonra onay görünümü. Timeout'ta süre ve 28 gün (40320 dk)
  sınırı modal aşamasında doğrulanır.
- **`MemberSelect`** — sahip + yetki kontrolü; timed-out üyede untimeout artık onay görünümüne gider.
- **`ModPanelView`** — `owner_id` taşır, `interaction_check` yalnızca paneli açana izin verir.
  Kick/Ban/Softban/Mute: `defer()` → yetki → üye seçimi. Purge/Unban/Slowmode: yetki → modal.
  Nuke: `defer()` → yetki → onay görünümü (tek tıkla nuke kaldırıldı).
  Lock/Unlock ve Slowmode geri alınabilir olduğu için onaysız kaldı ama yetki kontrolü eklendi.
- **`parse_purge_amount`** — saf (pure) doğrulama yardımcısı, birim test edilebilir.

### 2.2 `defer()` kuralı istisnası

Modal açan butonlarda `defer()` ilk satır olamaz: Discord'da modal, etkileşimin ilk yanıtı
olmak zorundadır; `defer` sonrası `send_modal` hata verir. Bu yüzden modal açan adımlarda
sıra **yetki kontrolü → `send_modal`** şeklindedir. Modal `on_submit`'lerinde, üye-seçimi
butonlarında ve onay butonlarında ilk satır `await interaction.response.defer(ephemeral=True)`'dir.

## 3. Testler — kırılma kanıtı → yeşil

Önce yeni akışı bekleyen testler yazıldı ve değişiklik öncesi çalıştırıldı:
**13 test, 13 hata** (yeni semboller yok: `ModConfirmView`, `UnbanModal`,
`evaluate_kumiho_permissions` import'u, buton callback imzaları). Uygulama sonrası:

```
$ python -m unittest tests.test_modpanel_ux
Ran 13 tests in 0.4s — OK
$ python -m py_compile Commands/administration/moderation.py — OK
```

`tests/test_modpanel_ux.py` kapsamı (canlı Discord yok, `AsyncMock` interaction/cog):

1. Purge modalı geçerli sayıda doğrudan silmez, onay görünümü gösterir, `amount` payload'ı doğru.
2. Purge modalı geçersiz sayıları (`abc`, `0`, `999`, `-5`) reddeder, onay göstermez.
3. Yetki yoksa purge modalı onay görünümü göstermez.
4. Onay butonu purge'u tam bir kez çalıştırır; Vazgeç hiç çalıştırmaz.
5. Panel sahibi olmayan kullanıcı onayı çalıştıramaz.
6. Kick `ReasonModal`'ı doğrudan kick atmaz, onay görünümü gösterir.
7. Timeout modalı geçersiz sürede onay göstermez; geçerli sürede payload `minutes` doğru.
8. Unban modalı → onay → `unban` tam uçtan uca.
9. Panelde Unban/Purge/Kick/Ban/Nuke butonları var; yetki yoksa Purge butonu modal açmaz;
   başka kullanıcı `interaction_check`'ten geçemez.

Not: Mevcut `tests/test_api_endpoints.py` ve `tests/test_backend_oracle.py` Oracle DB bağlantısı
gerektirdiği için bu ortamda çalıştırılmadı; değişiklikler yalnızca `moderation.py` ve yeni testi
etkiliyor, bu dosyalara dokunulmadı.

## 4. Walkthrough (admin gözünden, toplu silme)

1. Admin `f.modpanel` yazar → ephemeral panel açılır (Kick, Ban, Softban, Mute/Unmute, Unban,
   Purge, Nuke, Lock/Unlock, Slowmode).
2. **Purge** butonuna tıklar → bot yetkiyi kontrol edip modal açar: *"Silinecek Mesaj Sayısı"*.
3. Admin `50` yazar, gönderir → bot yetkiyi yeniden kontrol edip **onay** gösterir:
   *"Bu kanaldan 50 mesaj toplu silinecek. Onaylıyor musunuz?"* [✅ Onayla] [❌ Vazgeç].
4. Onayla → `f.purge 50` ile aynı yoldan silme yapılır, sonuç ve mod logu her zamanki gibi yazılır.
   Vazgeç → hiçbir şey silinmez.

Timeout/kick/ban'de adım 2 üye seçimi + sebep/süre modalı, unban'da ID modalıdır; onay adımı ortaktır.

## 5. Kapsam dışı

Push, deploy, SSH, `.env` ve DB şeması değişiklikleri yapılmadı. Metin komutları
(`f.kick @üye sebep` vb.) geriye dönük uyumlu olarak çalışmaya devam eder — panel, aynı
işlemlerin butonlu yoludur.
