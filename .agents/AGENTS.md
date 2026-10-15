# Kumiho Bot & Web Dashboard Rules

## Server Connection and Modifying Remote
1. **NO UNAUTHORIZED CONNECTIONS**: Do NOT connect to the VPS via SSH (e.g. `scp`, `ssh ubuntu@144.24.243.224`) without EXPLICIT permission from the USER for that specific operation.
2. **NO REMOTE BUILDS**: Never run `npm run build` or similar build commands on the server. The application is configured to run differently, and running build commands manually on the server will cause folder permission issues and crashes (e.g., EACCES errors on the `dist` folder).

## Local Environment & PM2
1. **WSL Environment**: The project relies on Linux environments. Whenever possible, terminal processes and server startups should be executed using WSL. 
2. **PM2 Process Manager**: If starting or managing the app, you MUST use `pm2` via WSL. Do not just run raw node/python unless requested.

## Database & Caching Standards
1. **Oracle Autonomous Cloud Database (Thin Mode)**: Herhangi bir aksi duruma ihtiyaç olmadıkça (sık çağrılan verilerin önbellek tablolarında tutulması haricinde) tüm kalıcı veriler Oracle DB üzerinde tutulacaktır. SQLite kodları (`sqlite3`, `aiosqlite`) kullanılmamalıdır.
2. **Connection Pool**: Veritabanı sorguları her zaman `core.database.Database` asenkron bağlantı havuzu üzerinden yürütülmelidir.

## Command Architecture & UI Standards
1. **No Slash Commands**: Slash (`/`) komutları kullanılmayacaktır.
2. **Prefix & Rich Embeds**: Tüm komutlar `f.` prefix'i ile çalışmalı ve `core.embed.EmbedBuilder` ile zenginleştirilmiş özel embed tasarımları döndürmelidir.
3. **Interactive Control Panels**: Yönetim ve admin işlemleri butonlar, seçim menüleri ve modallar içeren interaktif paneller (`f.modpanel`, `f.setup` vb.) üzerinden yönetilmelidir.

## Discord Interaction & Timeout Rules
1. **3-Second Timeout Protection (Defer First)**: Veritabanı sorgusu veya Discord API çağrısı içeren tüm Button, SelectMenu ve Modal işlemlerinde ilk satırda `await interaction.response.defer(ephemeral=...)` çağrılmalıdır. Yanıtlar `edit_original_response` veya `followup.send` ile verilmelidir.
2. **Rate Limiting**: Toplu kanal/rol işlemlerinde 429 Too Many Requests hatasını engellemek için `asyncio.sleep(0.5 - 1.0)` aralıkları kullanılmalıdır.

## Testing & Quality Assurance
1. **Pre-Commit Testing**: Herhangi bir değişiklik commitlenmeden önce ilgili test scriptleri veya birim testleri mutlaka çalıştırılmalıdır.
2. **Zero Breaking Changes**: Mevcut çalışan sistemler bozulmadan geriye dönük uyumluluk korunmalıdır.

## Documentation & Reporting Standards
1. **Report Header**: `docs/` klasöründeki her geliştirme raporu **kesinlikle Tarih ve Saat** bilgisi ile başlamalıdır.
2. **Commit Naming**: Rapor dosya adları en son commit hash'ini esas almalıdır: `docs/<commit_hash>-<ozellik>_report.md`.

## Project details
- Server IP: 144.24.243.224 (Ubuntu)
- Local Project Path: `C:\Users\kIrik\OneDrive - ABDULLAH GUL UNIVERSITESI\Masaüstü\kumiho`

Follow these instructions strictly whenever you load this project.
