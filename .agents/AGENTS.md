# Kumiho Bot & Web Dashboard Rules

## Server Connection and Modifying Remote
1. **NO UNAUTHORIZED CONNECTIONS**: Do NOT connect to the VPS via SSH (e.g. `scp`, `ssh ubuntu@144.24.243.224`) without EXPLICIT permission from the USER for that specific operation.
2. **NO REMOTE BUILDS**: Never run `npm run build` or similar build commands on the server. The application is configured to run differently, and running build commands manually on the server will cause folder permission issues and crashes (e.g., EACCES errors on the `dist` folder).

## Local Environment & PM2
1. **WSL Environment**: The project relies on Linux environments. Whenever possible, terminal processes and server startups should be executed using WSL.
2. **PM2 Process Manager**: If starting or managing the app, you MUST use `pm2` via WSL. Do not just run raw node/python unless requested.

## Database & Caching Standards
1. **Oracle Autonomous Cloud Database (Thin Mode)**: Unless a different approach is needed (except for caching frequently called data in cache tables), all persistent data will be kept on Oracle DB. SQLite code (`sqlite3`, `aiosqlite`) must not be used.
2. **Connection Pool**: Database queries must always be executed through the `core.database.Database` async connection pool.

## Command Architecture & UI Standards
1. **No Slash Commands**: Slash (`/`) commands will not be used.
2. **Prefix & Rich Embeds**: All commands must run with the `f.` prefix and return custom rich embed designs enriched with `core.embed.EmbedBuilder`.
3. **Interactive Control Panels**: Management and admin operations must be handled via interactive panels containing buttons, select menus, and modals (`f.modpanel`, `f.setup`, etc.).

## Discord Interaction & Timeout Rules
1. **3-Second Timeout Protection (Defer First)**: In all Button, SelectMenu, and Modal operations involving a database query or Discord API call, `await interaction.response.defer(ephemeral=...)` must be called on the first line. Responses must be given with `edit_original_response` or `followup.send`.
2. **Rate Limiting**: `asyncio.sleep(0.5 - 1.0)` intervals must be used in bulk channel/role operations to prevent 429 Too Many Requests errors.

## Testing & Quality Assurance
1. **Pre-Commit Testing**: Before any change is committed, the relevant test scripts or unit tests must be run.
2. **Zero Breaking Changes**: Backward compatibility must be preserved without breaking the currently working system.

## Documentation & Reporting Standards
1. **Report Header**: Every development report in the `docs/` folder must **absolutely start with Date and Time** information.
2. **Commit Naming**: Report file names must be based on the latest commit hash: `docs/<commit_hash>-<ozellik>_report.md`.

## Project details
- Server IP: 144.24.243.224 (Ubuntu)
- Local Project Path: `C:\Users\kIrik\OneDrive - ABDULLAH GUL UNIVERSITESI\Masaüstü\kumiho`

Follow these instructions strictly whenever you load this project.
