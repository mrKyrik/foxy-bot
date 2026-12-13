# Emulator transcript — emu-6

- Persona: `p1` (alex)
- Dil: `en`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p1 locale=tr
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> gercek dispatch (process_commands); bot: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- **2026-12-13T12:00:08+00:00** `button @ 2026-12-13T12:00:06+00:00` -> bot: 🔧 Genel Komutları🔧
- **2026-12-13T12:00:11+00:00** `button @ 2026-12-13T12:00:09+00:00` -> bot: ▶️ Örnekle Dene: 🔧 Genel
- **2026-12-13T12:00:14+00:00** `button @ 2026-12-13T12:00:12+00:00` -> bot: 🎮 Eğlence Komutları🎮; mesaj guncellendi: 🔧 Genel Komutları🔧
- **2026-12-13T12:00:17+00:00** `button @ 2026-12-13T12:00:15+00:00` -> bot: 💰 Ekonomi Komutları💰; mesaj guncellendi: 🎮 Eğlence Komutları🎮
- **2026-12-13T12:00:20+00:00** `button @ 2026-12-13T12:00:18+00:00` -> bot: 📈 Seviye Komutları📈; mesaj guncellendi: 💰 Ekonomi Komutları💰
- **2026-12-13T12:00:23+00:00** `button @ 2026-12-13T12:00:21+00:00` -> bot: 🎫 Bilet Komutları🎫; mesaj guncellendi: 📈 Seviye Komutları📈
- **2026-12-13T12:00:26+00:00** `button @ 2026-12-13T12:00:24+00:00` -> bot: 🛡️ Moderasyon Komutları🛡️; mesaj guncellendi: 🎫 Bilet Komutları🎫
- **2026-12-13T12:00:29+00:00** `button @ 2026-12-13T12:00:27+00:00` -> bot: 🎉 Tur tamam!; mesaj guncellendi: 🛡️ Moderasyon Komutları🛡️
- **2026-12-13T12:00:33+00:00** `message @ 2026-12-13T12:00:30+00:00` -> gercek dispatch (process_commands); bot: [dosya eklentisi: rank-1003.png]
- **2026-12-13T12:00:37+00:00** `message @ 2026-12-13T12:00:34+00:00` -> gercek dispatch (process_commands); bot: 🎖️ Rank Panel
- **2026-12-13T12:00:40+00:00** `button @ 2026-12-13T12:00:38+00:00` -> modal acildi (modal:rankcolor): 🎨 Rank Color
- **2026-12-13T12:00:43+00:00** `modal_submit @ 2026-12-13T12:00:41+00:00` -> bot: ✅ Color updated
- **2026-12-13T12:00:46+00:00** `button @ 2026-12-13T12:00:44+00:00` -> bot: [dosya eklentisi: rank-1003.png]
- **2026-12-13T12:00:50+00:00** `message @ 2026-12-13T12:00:47+00:00` -> gercek dispatch (process_commands); bot: alex's Avatar
- **2026-12-13T12:00:54+00:00** `message @ 2026-12-13T12:00:51+00:00` -> gercek dispatch (process_commands); bot: ❌ Something went wrong
- **2026-12-13T12:00:58+00:00** `message @ 2026-12-13T12:00:55+00:00` -> gercek dispatch (process_commands); bot: 🔧 userinfo 🔧
- **2026-12-13T12:01:02+00:00** `slash @ 2026-12-13T12:00:59+00:00` -> slash interaction (/userinfo): gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:01:06+00:00** `message @ 2026-12-13T12:01:03+00:00` -> gercek dispatch (process_commands); bot: 🤔 Did you mean this?
- **2026-12-13T12:01:08+00:00** `act hatasi` -> AttributeError("'FakeMessage' object has no attribute 'delete'")
- **2026-12-13T12:01:12+00:00** `message @ 2026-12-13T12:01:09+00:00` -> gercek dispatch (process_commands); bot: 🤔 Did you mean this?
- **2026-12-13T12:01:16+00:00** `message @ 2026-12-13T12:01:13+00:00` -> gercek dispatch (process_commands); bot: 🤔 Did you mean this?
- **2026-12-13T12:01:18+00:00** `act hatasi` -> AttributeError("'FakeMessage' object has no attribute 'delete'")
- **2026-12-13T12:01:22+00:00** `message @ 2026-12-13T12:01:19+00:00` -> gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:01:25+00:00** `button @ 2026-12-13T12:01:23+00:00` -> bot: **Example usage:** `f.userinfo [member]`

Type `f.help userinfo` for correct usa
- **2026-12-13T12:01:29+00:00** `message kanal=dm @ 2026-12-13T12:01:26+00:00` -> gercek dispatch (process_commands); bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:01:32+00:00** `mention @ 2026-12-13T12:01:30+00:00` -> mention act (<@1009> merhaba bot nasılsın): bot mention: urun prefix'i yalniz 'f.' (when_mentioned yok); sessizlik gercek davranis
- **2026-12-13T12:01:35+00:00** `mention @ 2026-12-13T12:01:33+00:00` -> mention act (<@1009> f.help): bot mention: urun prefix'i yalniz 'f.' (when_mentioned yok); sessizlik gercek davranis
- **2026-12-13T12:01:38+00:00** `message @ 2026-12-13T12:01:36+00:00` -> duz mesaj (bot yaniti yok)
- **2026-12-13T12:01:42+00:00** `message @ 2026-12-13T12:01:39+00:00` -> gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:01:46+00:00** `message @ 2026-12-13T12:01:43+00:00` -> gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:01:50+00:00** `message @ 2026-12-13T12:01:47+00:00` -> gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:01:54+00:00** `slash @ 2026-12-13T12:01:51+00:00` -> slash interaction (/userinfo alex): gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:01:58+00:00** `message @ 2026-12-13T12:01:55+00:00` -> gercek dispatch (process_commands); bot: ❓ Interactive Help Center ❓
- **2026-12-13T12:02:00+00:00** `select @ 2026-12-13T12:01:59+00:00` -> mesaj guncellendi: 🧭 General Tools 🧭
- **2026-12-13T12:02:04+00:00** `message @ 2026-12-13T12:02:01+00:00` -> gercek dispatch (process_commands); bot: ❌ Something went wrong
- **2026-12-13T12:02:08+00:00** `slash @ 2026-12-13T12:02:05+00:00` -> slash interaction (/banner): gercek dispatch (process_commands); bot: ⏳ Please wait a moment
- **2026-12-13T12:02:12+00:00** `message kanal=dm @ 2026-12-13T12:02:09+00:00` -> gercek dispatch (process_commands); bot: 🤔 Did you mean this?

## Mesajlar

- `2026-12-13T12:00:03+00:00` **alex**: f.tur
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: 🧭 Kumiho'ya Hoş Geldin — Hızlı Tur
- `2026-12-13T12:00:07+00:00` **Kumiho (bot)**: 🔧 Genel Komutları🔧
- `2026-12-13T12:00:10+00:00` **Kumiho (bot)**: ▶️ Örnekle Dene: 🔧 Genel
- `2026-12-13T12:00:13+00:00` **Kumiho (bot)**: 🎮 Eğlence Komutları🎮
- `2026-12-13T12:00:16+00:00` **Kumiho (bot)**: 💰 Ekonomi Komutları💰
- `2026-12-13T12:00:19+00:00` **Kumiho (bot)**: 📈 Seviye Komutları📈
- `2026-12-13T12:00:22+00:00` **Kumiho (bot)**: 🎫 Bilet Komutları🎫
- `2026-12-13T12:00:25+00:00` **Kumiho (bot)**: 🛡️ Moderasyon Komutları🛡️
- `2026-12-13T12:00:28+00:00` **Kumiho (bot)**: 🎉 Tur tamam!
- `2026-12-13T12:00:31+00:00` **alex**: f.rank
- `2026-12-13T12:00:32+00:00` **Kumiho (bot)**: [dosya eklentisi: rank-1003.png]
- `2026-12-13T12:00:35+00:00` **alex**: f.level
- `2026-12-13T12:00:36+00:00` **Kumiho (bot)**: 🎖️ Rank Panel
- `2026-12-13T12:00:39+00:00` **Kumiho (bot)**: modal
- `2026-12-13T12:00:42+00:00` **Kumiho (bot)**: ✅ Color updated
- `2026-12-13T12:00:45+00:00` **Kumiho (bot)**: [dosya eklentisi: rank-1003.png]
- `2026-12-13T12:00:48+00:00` **alex**: f.avatar
- `2026-12-13T12:00:49+00:00` **Kumiho (bot)**: alex's Avatar
- `2026-12-13T12:00:52+00:00` **alex**: f.userinfo
- `2026-12-13T12:00:53+00:00` **Kumiho (bot)**: ❌ Something went wrong
- `2026-12-13T12:00:56+00:00` **alex**: f.help userinfo
- `2026-12-13T12:00:57+00:00` **Kumiho (bot)**: 🔧 userinfo 🔧
- `2026-12-13T12:01:00+00:00` **alex**: /userinfo
- `2026-12-13T12:01:01+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:01:04+00:00` **alex**: f.hepl
- `2026-12-13T12:01:05+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
- `2026-12-13T12:01:10+00:00` **alex**: f.blabla
- `2026-12-13T12:01:11+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
- `2026-12-13T12:01:14+00:00` **alex**: f.rankk
- `2026-12-13T12:01:15+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
- `2026-12-13T12:01:20+00:00` **alex**: f.userinfo
- `2026-12-13T12:01:21+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:01:24+00:00` **Kumiho (bot)**: **Example usage:** `f.userinfo [member]`

Type `f.help userinfo` for correct usage.

Type `f.help` for the full command list.
- `2026-12-13T12:01:27+00:00` **alex**: f.help
- `2026-12-13T12:01:28+00:00` **Kumiho (bot)**: ❓ Interactive Help Center ❓
- `2026-12-13T12:01:31+00:00` **alex**: <@1009> merhaba bot nasılsın
- `2026-12-13T12:01:34+00:00` **alex**: <@1009> f.help
- `2026-12-13T12:01:37+00:00` **alex**: help
- `2026-12-13T12:01:40+00:00` **alex**: f.userinfo
- `2026-12-13T12:01:41+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:01:44+00:00` **alex**: f.whois
- `2026-12-13T12:01:45+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:01:48+00:00` **alex**: f.userinfo alex
- `2026-12-13T12:01:49+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:01:52+00:00` **alex**: /userinfo alex
- `2026-12-13T12:01:53+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:01:56+00:00` **alex**: f.help
- `2026-12-13T12:01:57+00:00` **Kumiho (bot)**: 🧭 General Tools 🧭
- `2026-12-13T12:02:02+00:00` **alex**: f.banner
- `2026-12-13T12:02:03+00:00` **Kumiho (bot)**: ❌ Something went wrong
- `2026-12-13T12:02:06+00:00` **alex**: /banner
- `2026-12-13T12:02:07+00:00` **Kumiho (bot)**: ⏳ Please wait a moment
- `2026-12-13T12:02:10+00:00` **alex**: f.blabla
- `2026-12-13T12:02:11+00:00` **Kumiho (bot)**: 🤔 Did you mean this?
