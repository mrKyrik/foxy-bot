import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { CALLBACK_TIMEOUT_MS, callbackPreExchangeErrorKey, mapCallbackExchangeError } from '../utils/authCallback';
import { motion } from 'framer-motion';
import { Loader } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext.jsx';

const RETRYABLE_KEYS = new Set(['common.callback_timed_out', 'common.callback_generic_failure', 'common.callback_no_token']);

const CallbackPage = () => {
  const { t } = useLocale();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [errorKey, setErrorKey] = useState(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    // Discord denial arrives WITHOUT a code: classify it before the
    // missing-code branch so it is never misreported as code-not-found.
    // Raw provider params/bodies are never rendered, only locale keys.
    const preExchangeKey = callbackPreExchangeErrorKey(searchParams);
    if (preExchangeKey) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- data-fetch effect; the initial-load setState is intentional
      setErrorKey(preExchangeKey);
      return;
    }
    const code = searchParams.get('code');
    const state = searchParams.get('state');

    const savedState = sessionStorage.getItem('oauth_state');
    const codeVerifier = sessionStorage.getItem('pkce_verifier');

    if (savedState && state !== savedState) {
      setErrorKey('common.callback_state_mismatch');
      return;
    }

    const exchangeCode = async () => {
      try {
        const redirectUri = `${window.location.protocol}//${window.location.host}/auth/callback`;
        const res = await axios.post(`${API_BASE_URL}/auth/discord/callback`, {
          code,
          redirect_uri: redirectUri,
          code_verifier: codeVerifier
        }, { withCredentials: true, timeout: CALLBACK_TIMEOUT_MS, signal: AbortSignal.timeout(CALLBACK_TIMEOUT_MS) });
        if (cancelled) return;
        if (res.data.token) {
          sessionStorage.removeItem('pkce_verifier');
          sessionStorage.removeItem('oauth_state');
          localStorage.setItem('kumiho_token', res.data.token);
          // Refresh token lives only in the HttpOnly cookie (set by the server); never in localStorage.
          // Reload to initialize contexts with new token
          window.location.href = '/'; 
        } else {
          setErrorKey('common.callback_no_token');
        }
      } catch (err) {
        if (cancelled) return;
        setErrorKey(mapCallbackExchangeError(err));
      }
    };

    exchangeCode();
    return () => { cancelled = true; };
  }, [searchParams, navigate, attempt]);

  const buttonStyle = { marginTop: '20px', padding: '10px 20px', background: '#333', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' };

  if (errorKey) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0a', color: '#ff4444' }}>
        <h2>{t('common.login_failed_title')}</h2>
        <p role="alert">{t(errorKey)}</p>
        <p style={{ color: '#aaa', maxWidth: '480px', textAlign: 'center' }}>{t('common.callback_support_hint')}</p>
        <div style={{ display: 'flex', gap: '12px' }}>
          {RETRYABLE_KEYS.has(errorKey) && (
            <button onClick={() => { setErrorKey(null); setAttempt((n) => n + 1); }} style={buttonStyle}>{t('common.callback_retry')}</button>
          )}
          <button onClick={() => navigate('/')} style={buttonStyle}>{t('common.back_to_login')}</button>
        </div>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0a', color: 'white' }}>
      <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1, ease: "linear" }}>
        <Loader size={48} color="#00ff88" />
      </motion.div>
      <h2 style={{ marginTop: '20px' }}>{t('common.connecting_with_discord')}</h2>
      <p style={{ color: '#aaa', maxWidth: '480px', textAlign: 'center', marginTop: '10px', lineHeight: 1.6 }}>{t('common.callback_connecting_hint')}</p>
    </div>
  );
};

export default CallbackPage;
