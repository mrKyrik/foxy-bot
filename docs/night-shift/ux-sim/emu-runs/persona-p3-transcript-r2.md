# Emulator transcript — emu-5

- Persona: `p3` (deniz)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p3 locale=tr
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:07+00:00** `select @ 2026-12-13T12:00:06+00:00` -> mesaj guncellendi: ⚙️ Yönetim ve Ayarlar ⚙️
- **2026-12-13T12:00:11+00:00** `message @ 2026-12-13T12:00:08+00:00` -> gercek dispatch (process_commands); bot: 🔨 modpanel 🔨
- **2026-12-13T12:00:15+00:00** `message @ 2026-12-13T12:00:12+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:00:19+00:00** `message @ 2026-12-13T12:00:16+00:00` -> gercek dispatch (process_commands); bot: 🔨 purge 🔨
- **2026-12-13T12:00:23+00:00** `message @ 2026-12-13T12:00:20+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:00:27+00:00** `slash @ 2026-12-13T12:00:24+00:00` -> slash interaction (/purge 20): gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:00:31+00:00** `message @ 2026-12-13T12:00:28+00:00` -> gercek dispatch (process_commands); bot: 🔨 warn 🔨
- **2026-12-13T12:00:35+00:00** `message @ 2026-12-13T12:00:32+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:00:39+00:00** `message @ 2026-12-13T12:00:36+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:00:42+00:00** `button @ 2026-12-13T12:00:40+00:00` -> bot: 🛡️ Moderasyon Komutları🛡️
- **2026-12-13T12:00:45+00:00** `button @ 2026-12-13T12:00:43+00:00` -> bot: ▶️ Örnekle Dene: 🛡️ Moderasyon
- **2026-12-13T12:00:49+00:00** `message @ 2026-12-13T12:00:46+00:00` -> gercek dispatch (process_commands); bot: 🔨 modlogs 🔨
- **2026-12-13T12:00:53+00:00** `message @ 2026-12-13T12:00:50+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:00:57+00:00** `message kanal=dm @ 2026-12-13T12:00:54+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:01:01+00:00** `message kanal=dm @ 2026-12-13T12:00:58+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:01:05+00:00** `message @ 2026-12-13T12:01:02+00:00` -> gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:01:08+00:00** `edit @ 2026-12-13T12:01:06+00:00` -> mesaj edit (urun=no-op: komut tekrar kosulmadi): m29
- **2026-12-13T12:01:12+00:00** `message @ 2026-12-13T12:01:09+00:00` -> gercek dispatch (process_commands); bot: 🏓 Pong!
- **2026-12-13T12:01:14+00:00** `act hatasi` -> AttributeError("'FakeMessage' object has no attribute 'delete'")
- **2026-12-13T12:01:17+00:00** `button @ 2026-12-13T12:01:15+00:00` -> bot: **Örnek kullanım:** `f.modpanel`

Doğru kullanım için `f.help modpanel` yazabili
- **2026-12-13T12:01:21+00:00** `message @ 2026-12-13T12:01:18+00:00` -> gercek dispatch (process_commands); bot: 🤔 Bunu mu demek istediniz?
- **2026-12-13T12:01:23+00:00** `act hatasi` -> AttributeError("'FakeMessage' object has no attribute 'delete'")
- **2026-12-13T12:01:27+00:00** `message @ 2026-12-13T12:01:24+00:00` -> gercek dispatch (process_commands); bot: ❌ Bu kritere uygun log bulunamadı.
- **2026-12-13T12:01:31+00:00** `message @ 2026-12-13T12:01:28+00:00` -> gercek dispatch (process_commands); bot: ❌ `unwarn` adında bir komut bulunamadı.
- **2026-12-13T12:01:35+00:00** `message @ 2026-12-13T12:01:32+00:00` -> gercek dispatch (process_commands); bot: ❌ `warnings` adında bir komut bulunamadı.
- **2026-12-13T12:01:39+00:00** `message @ 2026-12-13T12:01:36+00:00` -> gercek dispatch (process_commands); bot: 🔨 KAYIT 🔨
- **2026-12-13T12:01:43+00:00** `message @ 2026-12-13T12:01:40+00:00` -> gercek dispatch (process_commands); bot: 🔨 modlogs 🔨
- **2026-12-13T12:01:47+00:00** `message @ 2026-12-13T12:01:44+00:00` -> gercek dispatch (process_commands); bot: ℹ️ **Lütfen bir log türü belirtin.** 
**Geçerli türler:** `msg_delete, msg_edit,
- **2026-12-13T12:01:51+00:00** `message @ 2026-12-13T12:01:48+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:01:55+00:00** `message @ 2026-12-13T12:01:52+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi
- **2026-12-13T12:01:59+00:00** `message @ 2026-12-13T12:01:56+00:00` -> gercek dispatch (process_commands); bot: 🔨 KAYIT 🔨
- **2026-12-13T12:02:03+00:00** `message @ 2026-12-13T12:02:00+00:00` -> gercek dispatch (process_commands); bot: 🔨 KAYIT 🔨
- **2026-12-13T12:02:07+00:00** `message @ 2026-12-13T12:02:04+00:00` -> gercek dispatch (process_commands); bot: ❌ Yetki reddedildi

## Mesajlar

- `2026-12-13T12:00:03+00:00` **deniz**: f.help
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: ⚙️ Yönetim ve Ayarlar ⚙️
- `2026-12-13T12:00:09+00:00` **deniz**: f.help modpanel
- `2026-12-13T12:00:10+00:00` **Kumiho (bot)**: 🔨 modpanel 🔨
- `2026-12-13T12:00:13+00:00` **deniz**: f.modpanel
- `2026-12-13T12:00:14+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:00:17+00:00` **deniz**: f.help purge
- `2026-12-13T12:00:18+00:00` **Kumiho (bot)**: 🔨 purge 🔨
- `2026-12-13T12:00:21+00:00` **deniz**: f.purge 20
- `2026-12-13T12:00:22+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:00:25+00:00` **deniz**: /purge 20
- `2026-12-13T12:00:26+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:00:29+00:00` **deniz**: f.help warn
- `2026-12-13T12:00:30+00:00` **Kumiho (bot)**: 🔨 warn 🔨
- `2026-12-13T12:00:33+00:00` **deniz**: f.warn alex spam
- `2026-12-13T12:00:34+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:00:37+00:00` **deniz**: f.tur
- `2026-12-13T12:00:38+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:00:41+00:00` **Kumiho (bot)**: 🛡️ Moderasyon Komutları🛡️
- `2026-12-13T12:00:44+00:00` **Kumiho (bot)**: ▶️ Örnekle Dene: 🛡️ Moderasyon
- `2026-12-13T12:00:47+00:00` **deniz**: f.help modlogs
- `2026-12-13T12:00:48+00:00` **Kumiho (bot)**: 🔨 modlogs 🔨
- `2026-12-13T12:00:51+00:00` **deniz**: f.modlogs
- `2026-12-13T12:00:52+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:00:55+00:00` **deniz**: f.help
- `2026-12-13T12:00:56+00:00` **Kumiho (bot)**: ❓ Etkileşimli Yardım Merkezi ❓
- `2026-12-13T12:00:59+00:00` **deniz**: f.modpanel
- `2026-12-13T12:01:00+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:01:07+00:00` **deniz**: f.help
- `2026-12-13T12:01:04+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:01:10+00:00` **deniz**: f.ping
- `2026-12-13T12:01:11+00:00` **Kumiho (bot)**: 🏓 Pong!
- `2026-12-13T12:01:16+00:00` **Kumiho (bot)**: **Örnek kullanım:** `f.modpanel`

Doğru kullanım için `f.help modpanel` yazabilirsiniz.

Komut listesinin tamamı için `f.help` yazabilirsiniz.
- `2026-12-13T12:01:19+00:00` **deniz**: f.hepl
- `2026-12-13T12:01:20+00:00` **Kumiho (bot)**: 🤔 Bunu mu demek istediniz?
- `2026-12-13T12:01:25+00:00` **deniz**: f.dblog warn_add
- `2026-12-13T12:01:26+00:00` **Kumiho (bot)**: ❌ Bu kritere uygun log bulunamadı.
- `2026-12-13T12:01:29+00:00` **deniz**: f.help unwarn
- `2026-12-13T12:01:30+00:00` **Kumiho (bot)**: ❌ `unwarn` adında bir komut bulunamadı.
- `2026-12-13T12:01:33+00:00` **deniz**: f.help warnings
- `2026-12-13T12:01:34+00:00` **Kumiho (bot)**: ❌ `warnings` adında bir komut bulunamadı.
- `2026-12-13T12:01:37+00:00` **deniz**: f.help kayit
- `2026-12-13T12:01:38+00:00` **Kumiho (bot)**: 🔨 KAYIT 🔨
- `2026-12-13T12:01:41+00:00` **deniz**: f.help history
- `2026-12-13T12:01:42+00:00` **Kumiho (bot)**: 🔨 modlogs 🔨
- `2026-12-13T12:01:45+00:00` **deniz**: f.dblog
- `2026-12-13T12:01:46+00:00` **Kumiho (bot)**: ℹ️ **Lütfen bir log türü belirtin.** 
**Geçerli türler:** `msg_delete, msg_edit, ses_join, ses_switch, ses_stream, mod_role, mod_channel, mod_msg, srv_update, srv_emoji, srv_role, srv_perm, warn_add, warn_remove, ticket_create, ticket_close, app_create, app_accept, app_reject, invite_create, invite_use, role_add, role_remove`

Kullanım: `f.dblog <tür> [@kullanici] [sayi]`
- `2026-12-13T12:01:49+00:00` **deniz**: f.kayit
- `2026-12-13T12:01:50+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:01:53+00:00` **deniz**: f.kayit liste
- `2026-12-13T12:01:54+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
- `2026-12-13T12:01:57+00:00` **deniz**: f.help kayit liste
- `2026-12-13T12:01:58+00:00` **Kumiho (bot)**: 🔨 KAYIT 🔨
- `2026-12-13T12:02:01+00:00` **deniz**: f.help kayit uyari-sil
- `2026-12-13T12:02:02+00:00` **Kumiho (bot)**: 🔨 KAYIT 🔨
- `2026-12-13T12:02:05+00:00` **deniz**: f.kayit uyarilar
- `2026-12-13T12:02:06+00:00` **Kumiho (bot)**: ❌ Yetki reddedildi
