import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import axios from 'axios';
import { API_BASE_URL } from '../config';
import { getRequestError } from '../utils/apiError';
import { motion } from 'framer-motion';
import { Loader } from 'lucide-react';

const CallbackPage = () => {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState(null);

  useEffect(() => {
    const code = searchParams.get('code');
    const state = searchParams.get('state');
    
    if (!code) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      setError("Yetkilendirme kodu bulunamadı.");
      return;
    }

    const savedState = sessionStorage.getItem('oauth_state');
    const codeVerifier = sessionStorage.getItem('pkce_verifier');

    if (savedState && state !== savedState) {
      setError("Güvenlik hatası: State parametresi eşleşmiyor (CSRF şüphesi). Lütfen tekrar giriş yapın.");
      return;
    }

    const exchangeCode = async () => {
      try {
        const redirectUri = `${window.location.protocol}//${window.location.host}/auth/callback`;
        const res = await axios.post(`${API_BASE_URL}/auth/discord/callback`, { 
          code,
          redirect_uri: redirectUri,
          code_verifier: codeVerifier
        });
        if (res.data.token) {
          sessionStorage.removeItem('pkce_verifier');
          sessionStorage.removeItem('oauth_state');
          localStorage.setItem('kumiho_token', res.data.token);
          if (res.data.refresh_token) {
            localStorage.setItem('kumiho_refresh_token', res.data.refresh_token);
          }
          // Reload to initialize contexts with new token
          window.location.href = '/'; 
        } else {
          setError('Giriş yapılamadı. Sunucudan geçerli bir token alınamadı. Lütfen tekrar deneyin.');
        }
      } catch (err) {
        console.error(err);
        setError(getRequestError(err, 'Giriş yapılamadı. Lütfen tekrar deneyin.'));
      }
    };

    exchangeCode();
  }, [searchParams, navigate]);

  if (error) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0a', color: '#ff4444' }}>
        <h2>Giriş Başarısız</h2>
        <p>{error}</p>
        <button onClick={() => navigate('/')} style={{ marginTop: '20px', padding: '10px 20px', background: '#333', color: 'white', border: 'none', borderRadius: '5px', cursor: 'pointer' }}>Giriş Sayfasına Dön</button>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', height: '100vh', background: '#0a0a0a', color: 'white' }}>
      <motion.div animate={{ rotate: 360 }} transition={{ repeat: Infinity, duration: 1, ease: "linear" }}>
        <Loader size={48} color="#00ff88" />
      </motion.div>
      <h2 style={{ marginTop: '20px' }}>Discord ile Bağlanılıyor...</h2>
    </div>
  );
};

export default CallbackPage;
