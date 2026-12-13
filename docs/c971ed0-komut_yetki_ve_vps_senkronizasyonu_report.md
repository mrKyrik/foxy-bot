# Development Report: Command Authorization & Live Environment Synchronization

**Date:** October 16, 2026  
**Time:** 23:25  
**Commit:** `c971ed0`  
**Scope:** Web Dashboard Role Permissions, FastAPI Role Search Integration and Discord Bot Live Process Status  

---

## 1. Problems Detected and Root Cause Analysis

### Problem A: Discord Bot Cannot Find the Commands (`f.slowmode`, `f.softban` and the Old Mod Panel)
* **User Report:** When `f.slowmode` and `f.softban` were run over Discord, the `❌ Komut bulunamadı!` error was received and the `f.modpanel` menu showed its old 6-button form.
* **Root Cause:**
  - `Commands/administration/moderation.py` and the related documentation files were successfully updated at the previous stage and pushed to the GitHub repo with the hash `e3d4e0a`.
  - The deploy pipeline on GitHub Actions (`deploy-dashboard.yml`) only builds the React Dashboard project and copies the static `dist` folder to the VPS via SCP.
  - There is no automatic `git pull` or `pm2 restart` trigger for the Python Discord Bot and the FastAPI Web API.
  - Therefore, the bot process running under PM2 on the VPS (`144.24.243.224`) keeps running the old version in its memory.

### Problem B: Role Permission Cannot Be Added in the Web Panel ("rollere yetki ekleyemiyorum")
* **User Report:** Role permissions could not be assigned from the "🔍 Erişim izni için rol ekle..." field on the `Command Management` page.
* **Root Cause:**
  1. **Empty Search State:** The `RoleSearch` component was designed to return no results while the search box was empty (`query === ""`). When the user focused on or clicked the box, no dropdown menu appeared.
  2. **Database Endpoint & Oracle SQL Error:** The `/api/roles/{guild_id}` endpoint on the backend only queried the `roles` table in the database. This table is completely empty unless the `f.sync_roles` command is run manually on Discord. In addition, due to the `LIMIT 20` clause, an Oracle database syntax error (`ORA-00933`) was received and, because of the `except` block, `{"roles": []}` was always returned.
  3. **Missing Role Cache:** Since `roleCache` started empty for commands with previously defined permissions, raw numeric snowflake IDs were shown instead of role names in role labels.

---

## 2. Improvements Made and Solutions

### 1. `web/dashboard/src/pages/CommandManagementPage.jsx`
* **Live Discord Role Integration:** On page load, both command permissions and the server's live Discord roles (`/api/discord-roles/{guild_id}`) were fetched simultaneously.
* **Interactive RoleSearch Component:**
  - When the user clicks the box, it instantly lists all existing server roles in a dropdown menu.
  - When a search is performed, it provides instant client-side filtering (0ms delay).
  - A color dot representing the Discord role color is shown next to each role.
  - Already-assigned roles are filtered out of the search list, preventing duplicate selections.
* **Enriched Role Badges:**
  - Authorized roles are now labeled with the real role name and role color instead of the raw numeric ID.
  - Permission can be easily removed with the `✕` icon next to them.
* **Category-Based Bulk Role Assignment:** The role picker in the category header was also made compatible with live roles.

### 2. `web/api/main.py`
* **Hybrid `/api/roles/{guild_id}` Endpoint:**
  - Updated to fetch the server's current roles instantly via the Discord REST API (`DISCORD_TOKEN`).
  - On a possible API outage, a safe fallback is made to the Oracle DB table.
  - Results were standardized with both `{role_id, role_name, role_color}` and `{id, name, color}` keys.
* **Flexible Payload Support (`CommandPermUpdate`):** The `allowed_roles` field was updated to support both JSON string and Python list formats.

---

## 3. Live Environment (VPS) Synchronization Instruction

Per the `.agents/AGENTS.md` rule (`NO UNAUTHORIZED CONNECTIONS`), no SSH connection to the VPS was made without the user's explicit approval.

For the bot and backend on the server to recognize the new commands (`f.slowmode`, `f.softban` and the 8-button `f.modpanel`), the following commands need to be run in the server terminal:

```bash
cd /home/ubuntu/prc/foxy
git pull origin main
pm2 restart all
```
*(If the user permits, this operation can also be carried out automatically by us.)*
