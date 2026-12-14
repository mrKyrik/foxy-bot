# 🌐 Kumiho Bot - Web Dashboard

A modern, reactive, enterprise management panel developed for Kumiho Bot. This web interface lets server administrators easily configure the Discord bot through the browser, dynamically manage command permissions, and monitor server events in real time across 10 different audit logs.

---

## 🏛️ Architecture and Tech Stack

- **Core:** React 19 + Vite
- **Routing:** React Router v7 (`react-router-dom`)
- **Style & Animation:** Pure CSS modules, Framer Motion (`framer-motion`), modern Fluent/Microsoft-inspired dark & light theme design
- **Icon Set:** Lucide React (`lucide-react`)
- **Image Processing:** Cropper.js & `react-cropper` (Banner and avatar cropping engine)
- **Authentication:** Discord OAuth2 Flow (`LoginPage.jsx`, `CallbackPage.jsx`)
- **State Management:** React Context API (`GuildContext.jsx`)
- **API Communication:** Asynchronous REST calls to Python FastAPI backend endpoints with the Axios client

---

## 📂 Page and Module Structure

```
web/dashboard/src/
├── components/
│   ├── Navbar.jsx          # Server selector and user profile menu
│   ├── Sidebar.jsx         # 10 log categories and management pages menu
│   └── UserAvatar.jsx      # Discord CDN and default avatar fallback component
├── pages/
│   ├── LoginPage.jsx               # Discord OAuth2 login redirect page
│   ├── CallbackPage.jsx            # OAuth2 token exchange and session start
│   ├── OverviewPage.jsx            # Live server statistics and event feed
│   ├── SettingsPage.jsx            # Prefix, log channels, and system toggles
│   ├── CommandManagementPage.jsx   # Command-based role and channel permission matrix
│   ├── FormManagementPage.jsx      # Dynamic application/confession form builder
│   ├── PanelAuthPage.jsx           # Panel access controls and permission levels
│   ├── BannerUpload.jsx            # Custom server banner cropping and upload
│   └── [Logs]
│       ├── MessageLogPage.jsx      # Deleted and edited message logs
│       ├── VoiceLogPage.jsx        # Voice channel join, leave, stream, and camera logs
│       ├── ModLogPage.jsx          # Ban, kick, timeout, purge, and nuke logs
│       ├── RoleLogPage.jsx         # Member role add, remove, and synchronization
│       ├── ServerLogPage.jsx       # Server settings, emoji, and channel changes
│       ├── InviteLogPage.jsx       # Invite link creation and usage logs
│       ├── TicketLogPage.jsx       # Support ticket open and close records
│       ├── WarnLogPage.jsx         # Official user warning and strike history
│       ├── OdaLogPage.jsx          # Temporary private voice room lifecycle
│       └── AppLogPage.jsx          # Form and application approve/reject records
```

---

## 🚀 Local Development Environment Setup

### 1. Requirements
- Node.js 20.x or higher
- npm or pnpm / yarn

### 2. Installing Dependencies
```bash
cd web/dashboard
npm install
```

### 3. Environment Variables (.env)
Create `.env` or `.env.local` in the project root:
```env
VITE_API_BASE_URL=http://localhost:8000
VITE_DISCORD_CLIENT_ID=1505199750855659570
VITE_DISCORD_REDIRECT_URI=http://localhost:5173/callback
```

### 4. Starting the Development Server
```bash
npm run dev
```
The application starts by default at `http://localhost:5173`.

---

## 🔒 Authentication & Permission Hierarchy

1. **OAuth2 Flow:** When the user clicks `f.dashboard` or the button in the web interface, they are redirected to the Discord OAuth2 page (`identify`, `guilds` scopes are requested).
2. **Guild Management Control:** Only servers where the user has the `Administrator` or `Manage Guild` permission become active in the selection menu.
3. **Panel Access Controls:** By checking the `panel_access_controls` table kept by the bot on Oracle DB, the user's authority can be limited to Read (`read`) or Edit (`write`) only.

---

## 📦 Production Build

```bash
npm run build
```
Compiled static files are transferred to the `dist/` folder and are ready to be served on Nginx / Caddy / Cloudflare Pages.
*(Note: Do not run a build directly on the remote server; perform the build in the local environment or the CI/CD pipeline.)*
