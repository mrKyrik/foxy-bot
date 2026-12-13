# Emulator transcript — emu-2

- Persona: `p3` (deniz)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p3 locale=tr
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> gercek dispatch (process_commands); bot: ❓ Etkileşimli Yardım Merkezi ❓
- **2026-12-13T12:00:07+00:00** `select @ 2026-12-13T12:00:06+00:00` -> mesaj guncellendi: 🔨 Moderasyon 🔨
- **2026-12-13T12:00:11+00:00** `message @ 2026-12-13T12:00:08+00:00` -> gercek dispatch (process_commands); bot: ⚠️ İşlem Onayı
- **2026-12-13T12:00:15+00:00** `button @ 2026-12-13T12:00:12+00:00` -> bot: 🗑️ Mesajlar Silindi; bot: ✅ İşlem uygulandı: <#2001> kanalından mesajlar silinecek
- **2026-12-13T12:00:19+00:00** `message @ 2026-12-13T12:00:16+00:00` -> gercek dispatch (process_commands); bot: 🛡️ Moderatör Kontrol Paneli
- **2026-12-13T12:00:22+00:00** `button @ 2026-12-13T12:00:20+00:00` -> modal acildi (modal:purge): Mesajları Temizle
- **2026-12-13T12:00:25+00:00** `modal_submit @ 2026-12-13T12:00:23+00:00` -> bot: ⚠️ İşlem Onayı
- **2026-12-13T12:00:29+00:00** `button @ 2026-12-13T12:00:26+00:00` -> bot: 🗑️ Mesajlar Silindi; bot: ✅ İşlem uygulandı: <#2001> kanalından 20 mesaj toplu silinecek
- **2026-12-13T12:00:33+00:00** `message @ 2026-12-13T12:00:30+00:00` -> gercek dispatch (process_commands); bot: 🛡️ Moderatör Kontrol Paneli
- **2026-12-13T12:00:36+00:00** `button @ 2026-12-13T12:00:34+00:00` -> bot: Kimi uyaracaksınız?
- **2026-12-13T12:00:39+00:00** `select @ 2026-12-13T12:00:37+00:00` -> modal acildi (modal:reason): Uyarı - alex
- **2026-12-13T12:00:42+00:00** `modal_submit @ 2026-12-13T12:00:40+00:00` -> bot: ⚠️ İşlem Onayı
- **2026-12-13T12:00:46+00:00** `button @ 2026-12-13T12:00:43+00:00` -> bot: ⚠️ Uyarı Verildi; bot: ✅ İşlem uygulandı: <@1003> için `Uyarı` işlemi (Sebep: spam mesajlari)
- **2026-12-13T12:00:50+00:00** `message @ 2026-12-13T12:00:47+00:00` -> gercek dispatch (process_commands); bot: ⚠️ Uyarı Verildi
- **2026-12-13T12:00:54+00:00** `message @ 2026-12-13T12:00:51+00:00` -> gercek dispatch (process_commands); bot: ❌ Bir şeyler ters gitti
- **2026-12-13T12:00:58+00:00** `message @ 2026-12-13T12:00:55+00:00` -> gercek dispatch (process_commands); bot: ℹ️ Kullanım
- **2026-12-13T12:01:00+00:00** `act hatasi` -> TypeError("'NoneType' object is not subscriptable")
- **2026-12-13T12:01:04+00:00** `message @ 2026-12-13T12:01:01+00:00` -> gercek dispatch (process_commands); bot: 🛡️ Moderatör Kontrol Paneli
- **2026-12-13T12:01:07+00:00** `button @ 2026-12-13T12:01:05+00:00` -> bot: Geçmişini görmek istediğin üyeyi seç:
- **2026-12-13T12:01:10+00:00** `select @ 2026-12-13T12:01:08+00:00` -> bot: 📜 Mod Log
- **2026-12-13T12:01:13+00:00** `button @ 2026-12-13T12:01:11+00:00` -> bot: ❌ Geri alma uygulanamadı.
Durumu manuel düzeltmeniz gerekebilir.
- **2026-12-13T12:01:16+00:00** `button @ 2026-12-13T12:01:14+00:00` -> bot: ❌ Geri alma uygulanamadı.
Durumu manuel düzeltmeniz gerekebilir.
- **2026-12-13T12:01:18+00:00** `button @ 2026-12-13T12:01:17+00:00` -> stopped/disabled button cagrilmadi: modundo:btn_undo (mesaj m21)
- **2026-12-13T12:01:22+00:00** `message @ 2026-12-13T12:01:19+00:00` -> gercek dispatch (process_commands); bot: 📜 Mod Log
- **2026-12-13T12:01:26+00:00** `message @ 2026-12-13T12:01:23+00:00` -> gercek dispatch (process_commands); bot: 📜 Mod Log
- **2026-12-13T12:01:30+00:00** `message @ 2026-12-13T12:01:27+00:00` -> gercek dispatch (process_commands); bot: 📜 Mod Log
- **2026-12-13T12:01:34+00:00** `message @ 2026-12-13T12:01:31+00:00` -> gercek dispatch (process_commands); bot: ⚠️ Uyarı Verildi

## Mesajlar

- `2026-12-13T12:00:03+00:00` **deniz**: f.help
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: 🔨 Moderasyon 🔨
- `2026-12-13T12:00:09+00:00` **deniz**: f.purge 20
- `2026-12-13T12:00:10+00:00` **Kumiho (bot)**: ⚠️ İşlem Onayı
- `2026-12-13T12:00:13+00:00` **Kumiho (bot)**: 🗑️ Mesajlar Silindi
- `2026-12-13T12:00:14+00:00` **Kumiho (bot)**: ✅ İşlem uygulandı: <#2001> kanalından mesajlar silinecek
- `2026-12-13T12:00:17+00:00` **deniz**: f.modpanel
- `2026-12-13T12:00:18+00:00` **Kumiho (bot)**: 🛡️ Moderatör Kontrol Paneli
- `2026-12-13T12:00:21+00:00` **Kumiho (bot)**: modal
- `2026-12-13T12:00:24+00:00` **Kumiho (bot)**: ⚠️ İşlem Onayı
- `2026-12-13T12:00:27+00:00` **Kumiho (bot)**: 🗑️ Mesajlar Silindi
- `2026-12-13T12:00:28+00:00` **Kumiho (bot)**: ✅ İşlem uygulandı: <#2001> kanalından 20 mesaj toplu silinecek
- `2026-12-13T12:00:31+00:00` **deniz**: f.modpanel
- `2026-12-13T12:00:32+00:00` **Kumiho (bot)**: 🛡️ Moderatör Kontrol Paneli
- `2026-12-13T12:00:35+00:00` **Kumiho (bot)**: Kimi uyaracaksınız?
- `2026-12-13T12:00:38+00:00` **Kumiho (bot)**: modal
- `2026-12-13T12:00:41+00:00` **Kumiho (bot)**: ⚠️ İşlem Onayı
- `2026-12-13T12:00:44+00:00` **Kumiho (bot)**: ⚠️ Uyarı Verildi
- `2026-12-13T12:00:45+00:00` **Kumiho (bot)**: ✅ İşlem uygulandı: <@1003> için `Uyarı` işlemi (Sebep: spam mesajlari)
- `2026-12-13T12:00:48+00:00` **deniz**: f.warn alex tekrar eden spam
- `2026-12-13T12:00:49+00:00` **Kumiho (bot)**: ⚠️ Uyarı Verildi
- `2026-12-13T12:00:52+00:00` **deniz**: f.kayit uyarilar alex
- `2026-12-13T12:00:53+00:00` **Kumiho (bot)**: ❌ Bir şeyler ters gitti
- `2026-12-13T12:00:56+00:00` **deniz**: f.kayit uyarilar
- `2026-12-13T12:00:57+00:00` **Kumiho (bot)**: ℹ️ Kullanım
- `2026-12-13T12:01:02+00:00` **deniz**: f.modpanel
- `2026-12-13T12:01:03+00:00` **Kumiho (bot)**: 🛡️ Moderatör Kontrol Paneli
- `2026-12-13T12:01:06+00:00` **Kumiho (bot)**: Geçmişini görmek istediğin üyeyi seç:
- `2026-12-13T12:01:09+00:00` **Kumiho (bot)**: 📜 Mod Log
- `2026-12-13T12:01:12+00:00` **Kumiho (bot)**: ❌ Geri alma uygulanamadı.
Durumu manuel düzeltmeniz gerekebilir.
- `2026-12-13T12:01:15+00:00` **Kumiho (bot)**: ❌ Geri alma uygulanamadı.
Durumu manuel düzeltmeniz gerekebilir.
- `2026-12-13T12:01:20+00:00` **deniz**: f.modlogs alex 10 hafta
- `2026-12-13T12:01:21+00:00` **Kumiho (bot)**: 📜 Mod Log
- `2026-12-13T12:01:24+00:00` **deniz**: f.modlogs alex 10 hepsi
- `2026-12-13T12:01:25+00:00` **Kumiho (bot)**: 📜 Mod Log
- `2026-12-13T12:01:28+00:00` **deniz**: f.modlogs alex 10 xyzqq
- `2026-12-13T12:01:29+00:00` **Kumiho (bot)**: 📜 Mod Log
- `2026-12-13T12:01:32+00:00` **deniz**: f.warn alex son kontrol
- `2026-12-13T12:01:33+00:00` **Kumiho (bot)**: ⚠️ Uyarı Verildi

