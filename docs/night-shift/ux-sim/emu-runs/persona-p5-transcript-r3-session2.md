# Emulator transcript — emu-4

- Persona: `p5` (etkinlik)
- Dil: `tr`
- Sunucu: Example Community

## Turlar

- **2026-12-13T12:00:01+00:00** `session acildi` -> persona=p5 locale=tr
- **2026-12-13T12:00:05+00:00** `message @ 2026-12-13T12:00:02+00:00` -> gercek dispatch (process_commands); bot: ✅ Günlük Ödül Alındı
- **2026-12-13T12:00:09+00:00** `message @ 2026-12-13T12:00:06+00:00` -> gercek dispatch (process_commands); bot: ❌ Bir şeyler ters gitti
- **2026-12-13T12:00:13+00:00** `message @ 2026-12-13T12:00:10+00:00` -> gercek dispatch (process_commands); bot: ❌ Bir şeyler ters gitti
- **2026-12-13T12:00:17+00:00** `slash @ 2026-12-13T12:00:14+00:00` -> slash interaction (/pay uye 10): gercek dispatch (process_commands); bot: ⏳ Biraz bekleyin
- **2026-12-13T12:00:21+00:00** `message @ 2026-12-13T12:00:18+00:00` -> gercek dispatch (process_commands); bot: 💰 etkinlik Bakiyesi
- **2026-12-13T12:00:25+00:00** `message @ 2026-12-13T12:00:22+00:00` -> gercek dispatch (process_commands); bot: ⏳ Biraz bekleyin

## Mesajlar

- `2026-12-13T12:00:03+00:00` **etkinlik**: f.daily
- `2026-12-13T12:00:04+00:00` **Kumiho (bot)**: ✅ Günlük Ödül Alındı
- `2026-12-13T12:00:07+00:00` **etkinlik**: f.pay uye 10
- `2026-12-13T12:00:08+00:00` **Kumiho (bot)**: ❌ Bir şeyler ters gitti
- `2026-12-13T12:00:11+00:00` **etkinlik**: f.wallet <@1006>
- `2026-12-13T12:00:12+00:00` **Kumiho (bot)**: ❌ Bir şeyler ters gitti
- `2026-12-13T12:00:15+00:00` **etkinlik**: /pay uye 10
- `2026-12-13T12:00:16+00:00` **Kumiho (bot)**: ⏳ Biraz bekleyin
- `2026-12-13T12:00:19+00:00` **etkinlik**: f.wallet
- `2026-12-13T12:00:20+00:00` **Kumiho (bot)**: 💰 etkinlik Bakiyesi
- `2026-12-13T12:00:23+00:00` **etkinlik**: f.pay <@1006> 10
- `2026-12-13T12:00:24+00:00` **Kumiho (bot)**: ⏳ Biraz bekleyin
