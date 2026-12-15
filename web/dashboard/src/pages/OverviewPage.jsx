import { useEffect, useState, useContext } from 'react';
import axios from 'axios';
import { Activity, AlertTriangle, Shield, Clock, LayoutDashboard, RefreshCw, Volume2, MessageSquare, Wrench, CheckCircle2, Circle, ArrowRight, ListChecks } from 'lucide-react';
import { motion } from 'framer-motion';
import { Link } from 'react-router-dom';
import { GuildContext } from '../GuildContext';
import { useLocale } from '../i18n/LocaleContext.jsx';
import UserAvatar from '../components/UserAvatar';
import { API_BASE_URL } from '../config';
import DitherFox from '../components/DitherFox';
import { getRequestError } from '../utils/apiError';

const EVENT_TYPE_MAP = {
  ses_join: { label: 'Kanala Katıldı', color: 'var(--accent-green, #556B2F)', icon: Volume2 },
  ses_leave: { label: 'Kanaldan Ayrıldı', color: 'var(--accent-red, #65A30D)', icon: Volume2 },
  ses_switch_join: { label: 'Kanal Değiştirdi', color: 'var(--accent-blue, #556B2F)', icon: Volume2 },
  ses_switch_leave: { label: 'Kanal Değiştirdi', color: 'var(--accent-blue, #556B2F)', icon: Volume2 },
  ses_camera_on: { label: 'Kamera Açtı', color: 'var(--accent-green, #556B2F)', icon: Volume2 },
  ses_camera_off: { label: 'Kamera Kapattı', color: 'var(--text-muted, #7d8a68)', icon: Volume2 },
  ses_stream_on: { label: 'Yayın Başlattı', color: 'var(--accent, #4D7C0F)', icon: Volume2 },
  ses_stream_off: { label: 'Yayın Kapattı', color: 'var(--text-muted, #7d8a68)', icon: Volume2 },
  msg_delete: { label: 'Mesaj Silindi', color: 'var(--accent-red, #65A30D)', icon: MessageSquare },
  msg_edit: { label: 'Mesaj Düzenlendi', color: 'var(--accent-orange, #C2410C)', icon: MessageSquare },
  mod_msg_delete: { label: 'Yetkili Mesaj Sildi', color: 'var(--accent-red, #65A30D)', icon: MessageSquare },
  mod_channel: { label: 'Kanal Değişikliği', color: 'var(--accent-orange, #C2410C)', icon: Wrench },
  mod_role: { label: 'Rol Değişikliği', color: 'var(--color-purple, #78716C)', icon: Shield },
  srv_role: { label: 'Sunucu Rolü Güncellendi', color: 'var(--color-purple, #78716C)', icon: Shield },
  srv_perm: { label: 'İzin Güncellendi', color: 'var(--color-purple, #78716C)', icon: Shield },
  role_add: { label: 'Rol Verildi', color: 'var(--accent-green, #556B2F)', icon: Shield },
  role_remove: { label: 'Rol Alındı', color: 'var(--accent-red, #65A30D)', icon: Shield },
  role_sync_add: { label: 'Rol Eşitlendi', color: 'var(--accent-blue, #556B2F)', icon: Shield },
  ticket_create: { label: 'Talep Açıldı', color: 'var(--accent, #4D7C0F)', icon: Activity },
  ticket_close: { label: 'Talep Kapatıldı', color: 'var(--text-muted, #7d8a68)', icon: Activity },
  app_create: { label: 'Başvuru Yapıldı', color: 'var(--accent-blue, #556B2F)', icon: Activity },
  invite_use: { label: 'Davet Kullanıldı', color: 'var(--accent-green, #556B2F)', icon: Activity },
  oda_create: { label: 'Özel Oda Oluşturuldu', color: 'var(--accent-green, #556B2F)', icon: Volume2 },
  oda_delete: { label: 'Özel Oda Silindi', color: 'var(--accent-red, #65A30D)', icon: Volume2 },
  oda_update: { label: 'Özel Oda Güncellendi', color: 'var(--accent-orange, #C2410C)', icon: Volume2 },
  BAN: { label: 'Kullanıcı Yasaklandı', color: 'var(--accent-red, #65A30D)', icon: Shield },
  mod_ban: { label: 'Yetkili Ban Attı', color: 'var(--accent-red, #65A30D)', icon: Shield },
  PURGE: { label: 'Toplu Mesaj Silme', color: 'var(--accent-red, #65A30D)', icon: MessageSquare },
  NUKE: { label: 'Kanal Yenilendi (Nuke)', color: 'var(--accent-red, #65A30D)', icon: Wrench },
  ROLE_ADD: { label: 'Admin Rol Verdi', color: 'var(--accent-green, #556B2F)', icon: Shield },
  ROLE_REMOVE: { label: 'Admin Rol Aldı', color: 'var(--accent-red, #65A30D)', icon: Shield }
};

const OverviewPage = () => {
  const { activeGuildId, guilds } = useContext(GuildContext);
  const { t } = useLocale();
  const [stats, setStats] = useState(null);
  // Ilk-kurulum karti icin tek ekstra settings GET'i: null = henuz yuklenmedi/hata
  // (kart gosterilmez; uydurma "yapilmadi" durumu uretilmez).
  const [setup, setSetup] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  const fetchStats = async () => {
    if (!activeGuildId) { setLoading(false); return; }
    try {
      const res = await axios.get(`${API_BASE_URL}/stats/${activeGuildId}`);
      setStats(res.data);
      setLoadError('');
    } catch (e) {
      setLoadError(getRequestError(e, 'İstatistikler yüklenemedi. Lütfen tekrar deneyin.'));
    } finally {
      setLoading(false);
    }
  };

  // Tek ekstra GET: /settings/{guild} -> channels + language (SettingsPage ile ayni sozlesme).
  // Panel erisimi (/panel_auth, owner-only), f.setup hosgeldin mesaji ve akis varligi bu
  // sozlesmede yok; onlar kartta dogrulanamayan yol gosterme maddeleri olarak kalir.
  const fetchSetup = async () => {
    if (!activeGuildId) { setSetup(null); return; }
    try {
      const res = await axios.get(`${API_BASE_URL}/settings/${activeGuildId}`);
      const channels = res.data?.channels || {};
      const logChannelsConfigured = Object.values(channels).some(
        (v) => v !== null && v !== undefined && String(v).trim() !== ''
      );
      setSetup({ logChannelsConfigured, languageSet: Boolean(res.data?.language) });
    } catch {
      setSetup(null);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
    setLoading(true);
    fetchStats();

    // 10 saniyede bir otomatik yenile
    const interval = setInterval(fetchStats, 10000);
    return () => clearInterval(interval);
  }, [activeGuildId]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- guild degisince eski setup durumunu temizle; yeni fetch asagida
    setSetup(null);
    fetchSetup();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- fetchSetup her render'da yeniden kurulur; guild degisince tek sefer calisir
  }, [activeGuildId]);

  const activeGuild = guilds.find(g => g.id === activeGuildId);

  const formatEventInfo = (eventType) => {
    return EVENT_TYPE_MAP[eventType] || { label: eventType || 'Bilinmeyen İşlem', color: 'var(--accent-blue, #556B2F)', icon: Activity };
  };


  const relativeTime = (ts) => {
    if (!ts) return 'Bilinmiyor';
    // eslint-disable-next-line react-hooks/purity -- anlik saat gerekli (goruntu/preset hesabi)
    const diff = Date.now() - new Date(ts).getTime();
    const m = Math.floor(diff / 60000);
    if (m < 1) return 'az önce';
    if (m < 60) return `${m} dk önce`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h} sa önce`;
    const day = Math.floor(h / 24);
    if (day < 30) return `${day} g önce`;
    return new Date(ts).toLocaleDateString('tr-TR');
  };

  // Olay türünden ilgili log sayfasına — satır tıklanabilir olur
  const logRouteFor = (eventType = '') => {
    if (eventType.startsWith('ses_')) return '/logs/ses';
    if (eventType.startsWith('msg_') || eventType.startsWith('mod_msg')) return '/logs/mesaj';
    if (eventType.startsWith('mod_') || eventType === 'PURGE' || eventType === 'NUKE') return '/logs/mod';
    if (eventType.startsWith('srv_') || eventType.includes('channel') || eventType.includes('emoji')) return '/logs/sunucu';
    if (eventType.startsWith('warn_') || eventType.includes('uyari')) return '/logs/uyari';
    if (eventType.startsWith('role_') || eventType.startsWith('ROLE_')) return '/logs/rol';
    if (eventType.startsWith('ticket_')) return '/logs/ticket';
    if (eventType.startsWith('app_')) return '/logs/basvuru';
    if (eventType.startsWith('invite_')) return '/logs/davet';
    if (eventType.startsWith('oda_')) return '/logs/oda';
    if (eventType === 'BAN' || eventType === 'mod_ban') return '/logs/mod';
    return '/logs/ses';
  };

  // Ilk-kurulum maddeleri. done=true/false yalniz settings GET'inden uretilebilenler icin;
  // done=null = bu veri sozlesmesinden dogrulanamaz (panel erisimi, f.setup, akis varligi):
  // madde yol gosterme olarak durur, "yapilmadi" diye isaretlenmez ve karti gizlemez.
  const setupItems = setup ? [
    { key: 'log_channels', done: setup.logChannelsConfigured, to: '/logs/settings' },
    { key: 'language', done: setup.languageSet, to: '/logs/settings' },
    { key: 'panel_access', done: null, to: '/auth' },
    { key: 'welcome', done: null, to: null },
    { key: 'flows', done: null, to: '/flows' },
  ] : [];
  // Kart yalniz dogrulanabilir maddelerden biri eksikse gorunur; ikisi de tamamsa gizlenir.
  const showSetupCard = Boolean(setup && (!setup.logChannelsConfigured || !setup.languageSet));

  return (
    <div style={{ height: '100%', overflowY: 'auto', maxWidth: '1120px' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: '24px', marginBottom: '28px', flexWrap: 'wrap' }}>
        <div className="page-head">
          <div className="kicker" style={{ marginBottom: '10px' }}>
            <LayoutDashboard size={13} /> {activeGuild ? activeGuild.name : 'Kumiho Paneli'}
          </div>
          <h1 className="page-title">
            Genel <em>Bakış</em>
          </h1>
          <p className="page-sub">
            {activeGuild
              ? 'Sunucuda son zamanlarda olan bitenler — uyarılar, yetkili işlemleri ve son aktiviteler tek bakışta.'
              : 'Sunucu bilgileri yükleniyor…'}
          </p>
        </div>
        <button
          onClick={() => { setLoading(true); fetchStats(); fetchSetup(); }}
          style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '0.85rem', flex: 'none', marginTop: '6px' }}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} />
          Yenile
        </button>
      </header>

      {loadError && (
        <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {loadError}
        </div>
      )}

      {showSetupCard && (
        <motion.section
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3 }}
          className="glass-panel"
          style={{ marginBottom: '26px', padding: '10px 26px 14px' }}
          aria-label={t('overview.setup.title')}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0 6px', gap: '12px', flexWrap: 'wrap' }}>
            <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
              <ListChecks size={18} color="var(--accent)" /> {t('overview.setup.title')}
            </h2>
          </div>
          <p style={{ color: 'var(--text-secondary)', margin: '0 0 8px' }}>{t('overview.setup.subtitle')}</p>
          <div>
            {setupItems.map((item) => {
              const inner = (
                <>
                  <span className="activity-icon" aria-hidden="true">
                    {item.done === true
                      ? <CheckCircle2 size={16} color="var(--accent-green, #556B2F)" />
                      : <Circle size={16} color="var(--text-muted)" />}
                  </span>
                  <span style={{ flex: 1, minWidth: 0 }}>
                    <span style={{ display: 'block', fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.95rem' }}>
                      {t(`overview.setup.${item.key}.label`)}
                      {item.done === true && <span className="kicker" style={{ marginLeft: '10px' }}>{t('overview.setup.done')}</span>}
                    </span>
                    <span style={{ display: 'block', color: 'var(--text-muted)', fontSize: '0.83rem' }}>
                      {t(`overview.setup.${item.key}.desc`)}
                    </span>
                  </span>
                  {item.to && <ArrowRight size={15} color="var(--text-muted)" aria-hidden="true" />}
                </>
              );
              const rowStyle = item.to ? { textDecoration: 'none' } : {};
              return item.to ? (
                <Link key={item.key} to={item.to} className="activity-row" style={rowStyle}>{inner}</Link>
              ) : (
                <div key={item.key} className="activity-row" style={rowStyle}>{inner}</div>
              );
            })}
          </div>
        </motion.section>
      )}

      {stats ? (
        <>
          <motion.section
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="ledger"
            aria-label="Sunucu özeti"
          >
            <div className="ledger-cell">
              <div className="ledger-label"><AlertTriangle size={13} color="var(--accent-red)" /> Uyarılar</div>
              <div className="ledger-value" style={{ color: 'var(--accent-red)' }}>{Number(stats.total_warns || 0).toLocaleString('tr-TR')}</div>
              <div className="ledger-note">üyelere verilen ihtarlar</div>
            </div>
            <div className="ledger-cell">
              <div className="ledger-label"><Shield size={13} color="var(--accent-blue)" /> Yetkili İşlemleri</div>
              <div className="ledger-value">{Number(stats.total_admin_actions || 0).toLocaleString('tr-TR')}</div>
              <div className="ledger-note">moderatör hareketleri</div>
            </div>
            <div className="ledger-cell">
              <div className="ledger-label"><Activity size={13} color="var(--accent)" /> Toplam Log İşlemi</div>
              <div className="ledger-value">{Number(stats.total_logs || 0).toLocaleString('tr-TR')}</div>
              <div className="ledger-note">kayda geçen her şey</div>
            </div>
          </motion.section>

          {stats.top_channels && stats.top_channels.length > 0 && (
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.06, duration: 0.3 }}
              className="glass-panel"
              style={{ marginTop: '26px', padding: '10px 26px 14px' }}
              aria-label="En yoğun kanallar"
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0 6px' }}>
                <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <MessageSquare size={18} color="var(--accent)" /> En Yoğun Kanallar
                </h2>
                <span className="kicker">mesaj sayaçları</span>
              </div>
              <div>
                {stats.top_channels.map((entry, idx) => (
                  <div key={entry.channel_id} className="activity-row">
                    <span className="activity-icon"><MessageSquare size={16} color="var(--accent)" /></span>
                    <span style={{ flex: 1 }}>&lt;#{entry.channel_id}&gt;</span>
                    <span>{Number(entry.total || 0).toLocaleString('tr-TR')} mesaj</span>
                  </div>
                ))}
              </div>
            </motion.section>
          )}

          {stats.recent_logs && stats.recent_logs.length > 0 ? (
            <motion.section
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.12, duration: 0.3 }}
              className="glass-panel"
              style={{ marginTop: '26px', padding: '10px 26px 14px' }}
              aria-label="Son aktiviteler"
            >
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '16px 0 6px' }}>
                <h2 style={{ fontSize: '1.35rem', display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <Clock size={18} color="var(--accent)" /> Son Aktiviteler
                </h2>
                <span className="kicker">canlı defter</span>
              </div>
              <div>
                {stats.recent_logs.map((log, idx) => {
                  const evInfo = formatEventInfo(log.event_type);
                  const EventIcon = evInfo.icon;
                  return (
                    <a
                      key={idx}
                      href={logRouteFor(log.event_type)}
                      className="activity-row"
                      title="İlgili log sayfasını aç"
                      style={{ textDecoration: 'none' }}
                    >
                      <span className="activity-icon" aria-hidden="true">
                        <EventIcon size={16} color={evInfo.color} />
                      </span>
                      <UserAvatar
                        src={log.avatar_url}
                        userId={log.user_id}
                        size={38}
                        alt="avatar"
                        style={{ borderRadius: '10px', border: '1px solid var(--panel-border)', flex: 'none' }}
                      />
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', flexWrap: 'wrap' }}>
                          <span style={{ fontWeight: 700, color: 'var(--text-primary)', fontSize: '0.95rem' }}>{evInfo.label}</span>
                          {log.source === 'admin' && (
                            <span className="admin-chip">ADMIN</span>
                          )}
                        </div>
                        <div className="mono" style={{ color: 'var(--text-muted)', fontSize: '0.78rem', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                          {log.username ? `${log.username} (${log.user_id})` : (log.user_id ? `Kullanıcı: ${log.user_id}` : (log.details_text || 'İşlem'))}
                        </div>
                      </div>
                      <div
                        style={{ color: 'var(--text-secondary)', fontSize: '0.83rem', display: 'flex', alignItems: 'center', gap: '5px', flex: 'none', fontVariantNumeric: 'tabular-nums' }}
                        title={log.timestamp ? new Date(log.timestamp).toLocaleString('tr-TR') : undefined}
                      >
                        <Clock size={13} color="var(--text-muted)" />
                        {relativeTime(log.timestamp)}
                      </div>
                    </a>
                  );
                })}
              </div>
            </motion.section>
          ) : (
            <div className="glass-panel" style={{ marginTop: '26px', padding: '44px 32px', textAlign: 'center' }}>
              <DitherFox width={150} style={{ marginBottom: '10px' }} />
              <h3 style={{ fontSize: '1.3rem', marginBottom: '8px' }}>Henüz kayıt yok</h3>
              <p style={{ color: 'var(--text-secondary)' }}>Bu sunucuda bildirilecek bir aktivite görünmüyor. Bot olayları kaydettikçe defter burada dolacak.</p>
            </div>
          )}
        </>
      ) : (
        <div className="glass-panel" style={{ padding: '52px 32px', textAlign: 'center' }}>
          <DitherFox width={150} style={{ marginBottom: '10px' }} />
          <h3 style={{ fontSize: '1.4rem', marginBottom: '8px' }}>{loadError ? 'İstatistikler yüklenemedi' : 'Defter açılıyor…'}</h3>
          <p style={{ color: 'var(--text-secondary)' }}>{loadError ? 'Sunucu istatistikleri alınamadı. Yukarıdaki Yenile düğmesiyle tekrar deneyin.' : 'Sunucu istatistikleri alınıyor, lütfen bekleyin.'}</p>
        </div>
      )}
    </div>
  );
};

export default OverviewPage;
