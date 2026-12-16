import { useContext, useState } from 'react';
import { NavLink } from 'react-router-dom';
import { ServerOff } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { GuildContext } from '../GuildContext';
import { BOT_INVITE_URL } from '../config';
import TailMark from './TailMark';

// Shown instead of a blank panel when the signed-in user manages no
// guild (bot not added to any of their servers, or wrong account).
// `showBackLink` is for layouts outside the main panel (log layout).
// Onboarding: invite CTA + f.log first-setup step + a full re-check
// (fresh JWT via /auth/refresh), so a just-invited server appears
// without re-login instead of an eternal empty panel.
const NoGuildState = ({ showBackLink = false }) => {
  const { t } = useLocale();
  const ctx = useContext(GuildContext) || {};
  const { guildsLoading, refreshGuilds } = ctx;
  const [checking, setChecking] = useState(false);

  if (guildsLoading) {
    return (
      <div style={{ padding: '48px 32px', color: 'var(--text-secondary)' }} role="status">
        {t('guild.loading')}
      </div>
    );
  }

  const handleCheckAgain = async () => {
    if (!refreshGuilds || checking) return;
    setChecking(true);
    try {
      await refreshGuilds({ full: true });
    } finally {
      setChecking(false);
    }
  };

  return (
    <div style={{ padding: '32px', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div
        className="glass-panel"
        style={{ padding: '48px', textAlign: 'center', borderRadius: '16px', maxWidth: '520px' }}
      >
        <TailMark size={48} />
        <ServerOff size={40} style={{ color: 'var(--text-muted)', margin: '16px auto 20px', display: 'block' }} />
        <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '12px' }}>
          {t('guild.none_title')}
        </h2>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6 }}>{t('guild.none_desc')}</p>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6, marginTop: '10px' }}>{t('guild.none_hint')}</p>
        <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6, marginTop: '10px' }}>{t('guild.none_setup_step')}</p>
        <div style={{ marginTop: '24px', display: 'flex', gap: '12px', justifyContent: 'center', flexWrap: 'wrap' }}>
          <a
            href={BOT_INVITE_URL}
            target="_blank"
            rel="noreferrer"
            className="nav-item"
            style={{ display: 'inline-flex', textDecoration: 'none' }}
          >
            {t('guild.none_invite')}
          </a>
          <button
            type="button"
            onClick={handleCheckAgain}
            disabled={checking || !refreshGuilds}
            className="nav-item"
            style={{ display: 'inline-flex' }}
          >
            {t('guild.none_check_again')}
          </button>
        </div>
        {showBackLink && (
          <div style={{ marginTop: '24px' }}>
            <NavLink to="/" className="nav-item" style={{ display: 'inline-flex', textDecoration: 'none' }}>
              {t('common.back_to_main_panel')}
            </NavLink>
          </div>
        )}
      </div>
    </div>
  );
};

export default NoGuildState;
