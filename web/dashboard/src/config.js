/**
 * src/config.js
 * -------------
 * Uygulama genelinde kullanılan merkezi yapılandırma.
 * Production deploy'da sadece bu dosyayı güncellemek yeterlidir.
 */

// İzlenecek Discord sunucusunun ID'si
// export const GUILD_ID = "1494456063729078294"; // Artık Context üzerinden dinamik yönetiliyor

import axios from 'axios';
import { AUTH_REASON_STORAGE_KEY } from './utils/authCallback';

// Forced logout (401 after failed refresh, or non-opt-out 403): keep the
// token-wipe semantics, but stash the status first so the login page can
// show a brief localized reason (session expired / no permission)
// instead of silently reloading with no explanation.
function forceLogout(status) {
  try { sessionStorage.setItem(AUTH_REASON_STORAGE_KEY, String(status)); } catch { /* storage unavailable: reason is best-effort */ }
  localStorage.removeItem('kumiho_token');
  localStorage.removeItem('kumiho_active_guild');
  window.location.href = '/';
}

// İstek zaman aşımı: takılan backend UI'ı sonsuz loading'de bırakmasın (refresh dahil, singleton defaults)
axios.defaults.timeout = 10000;

// Refresh token HttpOnly cookie'de: tüm istekler cookie göndersin
axios.defaults.withCredentials = true;

// FastAPI backend'in base URL'si
// Dev: http://localhost:3001/api
// Prod: https://api.kumiho.bot/api
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 
  (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1' 
    ? `http://${window.location.hostname}:3001/api` 
    : `${window.location.protocol}//${window.location.host}/api`);

// Bot invite URL (zero-guild onboarding). Same construction as
// core/onboarding.py INVITE_URL and web/docs/docusaurus.config.js:
// client id from VITE_DISCORD_CLIENT_ID (same env LoginPage uses),
// Administrator permission, bot + applications.commands scopes.
export const BOT_INVITE_URL =
  'https://discord.com/oauth2/authorize' +
  `?client_id=${import.meta.env.VITE_DISCORD_CLIENT_ID || '1514724443824328744'}` +
  '&permissions=8&scope=bot%20applications.commands';

// Fresh guild list = POST /auth/refresh (re-derives allowed guilds live
// from Discord and returns a new access token) then GET /guilds. The
// plain GET /guilds alone returns the JWT snapshot from login time,
// which predates any server the bot was invited to afterwards.
export async function refreshAccessTokenAndGuilds() {
  const res = await axios.post(`${API_BASE_URL}/auth/refresh`, {}, {
    headers: { 'X-Kumiho-Refresh': '1' },
    withCredentials: true,
    timeout: 10000,
  });
  if (res.data?.token) {
    localStorage.setItem('kumiho_token', res.data.token);
  }
  const guildsRes = await axios.get(`${API_BASE_URL}/guilds`, { timeout: 10000 });
  return guildsRes.data?.guilds || [];
}
axios.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('kumiho_token');
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor: 401 alınırsa refresh yapmayı dene, olmazsa veya 403 ise token'ı sil ve çık
axios.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    // 401 hatası aldıysak ve daha önce retry yapmadıysak (refresh isteğinin kendisi hariç)
    if (error.response && error.response.status === 401 && !originalRequest._retry
        && !String(originalRequest.url || '').includes('/auth/refresh')) {
      originalRequest._retry = true;

      try {
        // Refresh token yalnizca HttpOnly cookie'de; body'de token gonderilmez.
        // X-Kumiho-Refresh: cookie'li POST icin CSRF derin savunma basligi.
        const res = await axios.post(`${API_BASE_URL}/auth/refresh`, {}, {
          headers: { 'X-Kumiho-Refresh': '1' },
          withCredentials: true,
        });
        if (res.data.token) {
          localStorage.setItem('kumiho_token', res.data.token);
          // Başarılı olursa orjinal isteği yeni token ile tekrar dene
          originalRequest.headers['Authorization'] = `Bearer ${res.data.token}`;
          return axios(originalRequest);
        }
      } catch (refreshError) {
        // Refresh de patlarsa her şeyi temizle (nedeni login'de gösterilir)
        forceLogout(refreshError.response?.status || 401);
        return Promise.reject(refreshError);
      }
    }

    // Refresh yoksa veya 403 yetkisizlik hatasıysa (sayfa bazlı opt-out'u olan
    // istekler kendi reddini yerinde gösterir; örn. akışlar kill-switch 403'ü)
    if (error.response && (error.response.status === 401 || error.response.status === 403)) {
      if (error.response.status === 403 && originalRequest?.skipForbiddenLogout) {
        return Promise.reject(error);
      }
      forceLogout(error.response.status);
    }
    return Promise.reject(error);
  }
);
