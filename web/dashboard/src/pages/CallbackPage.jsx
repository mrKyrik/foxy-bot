import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { motion } from 'framer-motion';
import { Loader } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext.jsx';

const CallbackPage = () => {
  const { t } = useLocale();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState(null);

  useEffect(() => {
    const code = searchParams.get('code');
    const state = searchParams.get('state');
    
    if (!code) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- data-fetch effect; the initial-load setState is intentional
      setError(t('common.callback_no_code'));
      return;
    }

    const savedState = sessionStorage.getItem('oauth_state');
    const codeVerifier = sessionStorage.getItem('pkce_verifier');

    if (savedState && state !== savedState) {
      setError(t('common.callback_state_mismatch'));
      return;
    }

    const exchangeCode = async () => {
      try {
        const redirectUri = `${window.location.protocol}//${window.location.host}/auth/callback`;
        const res = await axios.post(`${API_BASE_URL}/auth/discord/callback`, {
          code,
          redirect_uri: redirectUri,
          code_verifier: codeVerifier
        }, { withCredentials: true });
        if (res.data.token) {
          sessionStorage.removeItem('pkce_verifier');
          sessionStorage.removeItem('oauth_state');
          localStorage.setItem('kumiho_token', res.data.token);
          // Refresh token lives only in the HttpOnly cookie (set by the server); never in localStorage.
          // Reload to initialize contexts with new token
          window.location.href = '/'; 
        } else {
          setError(t('common.callback_no_token'));
        }
      } catch (err) {
        console.error(err);
        setError(getRequestError(err, t('common.login_failed')));
      }
    };

    exchangeCode();
  }, [searchParams, navigate, t]);

  if (error) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0a', color: '#ff4444' }}>
        <h2>{t('common.login_failed_title')}</h2>
        <p>{error}</p>
        <button onClick={() => navigate('/')} style={{ marginTop: '20px', padding: '10px 20px', background: '#333', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>{t('common.back_to_login')}</button>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0a', color: 'white' }}>
      <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1, ease: "linear" }}>
        <Loader size={48} color="#00ff88" />
      </motion.div>
      <h2 style={{ marginTop: '20px' }}>{t('common.connecting_with_discord')}</h2>
    </div>
  );
};

export default CallbackPage;
