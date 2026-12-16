import { useState, useEffect } from 'react';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { AUTH_REASON_STORAGE_KEY, authFailureReasonKey } from '../utils/authCallback';
import { motion } from 'framer-motion';
import DitherFox from '../components/DitherFox';
import LanguageSwitcher from '../components/LanguageSwitcher.jsx';
import { useLocale } from '../i18n/LocaleContext.jsx';
import './Login.css';

const LoginPage = () => {
  const { t } = useLocale();
  // null until /global_stats settles: never present a fabricated 0/0.
  const [stats, setStats] = useState(null);
  const [statsError, setStatsError] = useState(false);
  const [loginError, setLoginError] = useState('');
  // Forced-logout reason stashed by the 401/403 interceptor (config.js);
  // consumed once here so the reload explains itself instead of vanishing.
  const [authReasonKey] = useState(() => {
    try {
      const raw = sessionStorage.getItem(AUTH_REASON_STORAGE_KEY);
      sessionStorage.removeItem(AUTH_REASON_STORAGE_KEY);
      return authFailureReasonKey(Number(raw));
    } catch { return null; }
  });

  // Generate the PKCE code verifier and challenge
  const generateCodeVerifier = () => {
    const array = new Uint8Array(32);
    crypto.getRandomValues(array);
    return btoa(String.fromCharCode(...array))
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=/g, '');
  };

  const generateCodeChallenge = async (verifier) => {
    const encoder = new TextEncoder();
    const data = encoder.encode(verifier);
    const digest = await crypto.subtle.digest('SHA-256', data);
    return btoa(String.fromCharCode(...new Uint8Array(digest)))
      .replace(/\+/g, '-')
      .replace(/\//g, '_')
      .replace(/=/g, '');
  };

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const res = await axios.get(`${API_BASE_URL}/global_stats`);
        setStats(res.data);
        setStatsError(false);
      } catch (err) {
        console.error("Global stats fetch error:", err);
        setStatsError(true);
      }
    };
    fetchStats();
  }, []);

  const handleLogin = async () => {
    setLoginError('');
    try {
      // Generate PKCE parameters
      const codeVerifier = generateCodeVerifier();
      const codeChallenge = await generateCodeChallenge(codeVerifier);
      
      // State parameter (CSRF protection)
      const state = crypto.randomUUID();
      
      // Store code verifier and state in sessionStorage
      sessionStorage.setItem('pkce_verifier', codeVerifier);
      sessionStorage.setItem('oauth_state', state);
      
      const clientId = import.meta.env.VITE_DISCORD_CLIENT_ID || '1514724443824328744';
      const redirectUri = import.meta.env.VITE_DISCORD_REDIRECT_URI || `${window.location.protocol}//${window.location.host}/auth/callback`;
      
      const DISCORD_OAUTH_URL = `https://discord.com/api/oauth2/authorize?client_id=${clientId}&redirect_uri=${encodeURIComponent(redirectUri)}&response_type=code&scope=identify%20guilds&state=${state}&code_challenge=${codeChallenge}&code_challenge_method=S256`;
      
      window.location.href = DISCORD_OAUTH_URL;
    } catch (err) {
      console.error("Login error:", err);
      setLoginError(getRequestError(err, t('common.login_start_failed')));
    }
  };

  return (
    <div className="login-page-container">
      <a href="https://foxy-bot.duckdns.org" className="back-to-home-btn">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M19 12H5M12 19l-7-7 7-7"/>
        </svg>
        {t('common.back_to_home')}
      </a>

      {/* Pre-login language switcher (LocaleProvider wraps both auth
          branches): bare-root visitors no longer need to know the /de
          path-locale trick; setLocale preserves the current suffix. */}
      <div className="login-lang-switcher">
        <LanguageSwitcher compact selectStyle={{ width: 'auto', minWidth: '140px' }} />
      </div>

      <div className="login-tails" aria-hidden="true">
        <DitherFox width={420} />
      </div>

      <motion.main
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: 'easeOut' }}
        className="login-content"
      >
        <div className="kicker" style={{ marginBottom: '14px' }}>{t('common.login_kicker')}</div>
        <h1 className="login-title">Kumiho<span className="login-title-dot">.</span></h1>
        <p className="login-subtitle">
          {t('common.login_subtitle')}
        </p>

        {loginError && (
          <p role="alert" className="terms-text" style={{ color: 'var(--accent-red, #ff4444)' }}>{loginError}</p>
        )}
        {!loginError && authReasonKey && (
          <p role="alert" className="terms-text" style={{ color: 'var(--accent-red, #ff4444)' }}>{t(authReasonKey)}</p>
        )}

        <p className="login-who-can-enter">{t('common.login_who_can_enter')}</p>

        <button onClick={handleLogin} className="discord-login-btn">
          <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M19.27 5.33C17.94 4.71 16.5 4.26 15 4a.09.09 0 0 0-.07.03c-.18.33-.39.76-.53 1.09a16.09 16.09 0 0 0-4.8 0c-.14-.33-.35-.76-.53-1.09a.09.09 0 0 0-.07-.03c-1.5.26-2.93.71-4.27 1.33a.08.08 0 0 0-.05.05C1.86 10.74.83 16.08 1.13 21.36a.07.07 0 0 0 .03.05c1.8 1.32 3.53 2.12 5.24 2.65a.09.09 0 0 1 .09.01c.11.09.23.18.34.26a.09.09 0 0 1-.01.15c-.52.31-1.08.58-1.66.8a.09.09 0 0 0-.04.12c.35.61.73 1.18 1.14 1.74a.09.09 0 0 0 .1.03c1.71-.53 3.44-1.33 5.24-2.65a.07.07 0 0 0 .03-.05c.36-6.01-.98-11.23-3.6-15.98a.08.08 0 0 0-.05-.05ZM8.5 16.5c-1.12 0-2.03-.99-2.03-2.2s.9-2.2 2.03-2.2c1.13 0 2.04.99 2.03 2.2 0 1.21-.9 2.2-2.03 2.2Zm7 0c-1.12 0-2.03-.99-2.03-2.2s.9-2.2 2.03-2.2c1.13 0 2.04.99 2.03 2.2 0 1.21-.9 2.2-2.03 2.2Z"/>
          </svg>
          {t('common.login_with_discord')}
        </button>

        <p className="login-privacy-note">{t('common.login_privacy_note')}</p>

        <div className="login-ledger" aria-label={t('common.login_totals_aria')}>
          <div className="login-ledger-row">
            <span className="login-ledger-label">{t('common.total_servers')}</span>
            <span className="login-ledger-value">{!statsError && stats?.total_guilds != null ? stats.total_guilds : '—'}</span>
          </div>
          <div className="login-ledger-row">
            <span className="login-ledger-label">{t('common.total_users')}</span>
            <span className="login-ledger-value">{!statsError && stats?.total_users != null ? stats.total_users : '—'}</span>
          </div>
        </div>
        {statsError && (
          <p className="terms-text">{t('common.stats_unavailable')}</p>
        )}

        <p className="terms-text">
          {t('common.login_terms_before')}{' '}
          <a href="https://discord.com/terms" target="_blank" rel="noopener noreferrer" className="terms-link">{t('common.login_terms_of_service')}</a>{' '}
          {t('common.login_terms_and')}{' '}
          <a href="https://discord.com/privacy" target="_blank" rel="noopener noreferrer" className="terms-link">{t('common.login_privacy_policy')}</a>{t('common.login_terms_after')}
        </p>
      </motion.main>

      <div className="login-foot-note" aria-hidden="true">{t('common.login_foot_note')}</div>
    </div>
  );
};

export default LoginPage;
