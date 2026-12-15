import { useContext } from 'react';
import { NavLink } from 'react-router-dom';
import { ServerOff } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { GuildContext } from '../GuildContext';
import TailMark from './TailMark';

// Shown instead of a blank panel when the signed-in user manages no
// guild (bot not added to any of their servers, or wrong account).
// `showBackLink` is for layouts outside the main panel (log layout).
const NoGuildState = ({ showBackLink = false }) => {
  const { t } = useLocale();
  const { guildsLoading } = useContext(GuildContext) || {};

  if (guildsLoading) {
    return (
      <div style={{ padding: '48px 32px', color: 'var(--text-secondary)' }} role="status">
        {t('guild.loading')}
      </div>
    );
  }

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
