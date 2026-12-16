import { useState, useRef, useEffect, useId } from 'react';
import { Clock } from 'lucide-react';
import { useLocale } from '../i18n/LocaleContext.jsx';

const PRESETS = [
  { labelKey: 'logs.timepicker.preset_1h', hours: 1 },
  { labelKey: 'logs.timepicker.preset_24h', hours: 24 },
  { labelKey: 'logs.timepicker.preset_7d', hours: 24 * 7 },
  { labelKey: 'logs.timepicker.preset_30d', hours: 24 * 30 },
];

const GlobalTimePicker = ({ setFetchRange }) => {
  const { t } = useLocale();
  const [mode, setMode] = useState('preset'); // 'preset' or 'custom'
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef(null);
  const uid = useId().replace(/:/g, '');
  const startId = `${uid}-start`;
  const endId = `${uid}-end`;
  const [customError, setCustomError] = useState('');
  
  // Custom date states
  const [customStart, setCustomStart] = useState(() => {
    const d = new Date();
    d.setHours(d.getHours() - 24);
    // Convert to YYYY-MM-DDTHH:MM for datetime-local input
    return d.toISOString().slice(0, 16);
  });
  
  const [customEnd, setCustomEnd] = useState(() => {
    return new Date().toISOString().slice(0, 16);
  });

  const applyPreset = (hours) => {
    // eslint-disable-next-line react-hooks/purity -- anlik saat gerekli (goruntu/preset hesabi)
    const end = Date.now();
    const start = end - (hours * 60 * 60 * 1000);
    setFetchRange({ start, end, isLive: true, hours });
    setMode('preset');
    setIsOpen(false);
  };

  const applyCustom = () => {
    if (!customStart || !customEnd) return;
    const start = new Date(customStart).getTime();
    const end = new Date(customEnd).getTime();
    if (start >= end) {
      setCustomError(t('logs.timepicker.end_after_start_alert'));
      return;
    }
    setCustomError('');
    setFetchRange({ start, end, isLive: false });
    setMode('custom');
    setIsOpen(false);
  };

  // Dışarı tıklayınca dropdown'ı kapat
  useEffect(() => {
    if (!isOpen) return;
    const handleClickOutside = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen]);

  return (
    <div ref={containerRef} style={{ position: 'relative', zIndex: 50 }}>
      <button 
        onClick={() => { setIsOpen(!isOpen); setCustomError(''); }}
        style={{ 
          display: 'flex', alignItems: 'center', gap: '8px', 
          padding: '8px 16px', borderRadius: '6px', 
          background: '#ffffff', border: '1px solid var(--border-color)', 
          color: 'var(--text-primary)', fontSize: '0.95rem',
          cursor: 'pointer'
        }}
      >
        <Clock size={18} />
        {mode === 'preset' ? t('logs.timepicker.range_label') : t('logs.timepicker.custom_label')}
      </button>

      {isOpen && (
        <div style={{ 
          position: 'absolute', top: '100%', right: 0, marginTop: '8px',
          background: '#1a1b1e', border: '1px solid var(--border-color)',
          borderRadius: '8px', width: '320px', padding: '16px',
          boxShadow: '0 10px 30px rgba(17,21,8,0.25)',
          display: 'flex', flexDirection: 'column', gap: '16px',
          backdropFilter: 'blur(10px)'
        }}>
          
          <div>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase' }}>{t('logs.timepicker.quick_select')}</div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {PRESETS.map(p => (
                <button 
                  key={p.hours}
                  onClick={() => applyPreset(p.hours)}
                  style={{
                    padding: '6px 12px', background: '#ffffff', 
                    border: '1px solid var(--border-color)', borderRadius: '4px',
                    color: 'var(--text-primary)', cursor: 'pointer', fontSize: '0.9rem',
                    flex: '1 1 calc(50% - 8px)'
                  }}
                >
                  {t(p.labelKey)}
                </button>
              ))}
            </div>
          </div>

          <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px' }}>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '8px', textTransform: 'uppercase' }}>{t('logs.timepicker.custom_range')}</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div>
                <label htmlFor={startId} style={{ display: 'block', fontSize: '0.85rem', marginBottom: '4px' }}>{t('logs.timepicker.start')}</label>
                <input id={startId} 
                  type="datetime-local" 
                  value={customStart}
                  onChange={(e) => setCustomStart(e.target.value)}
                  style={{ width: '100%', padding: '8px', background: '#ffffff', border: '1px solid var(--border-color)', borderRadius: '4px', color: 'var(--text-primary)', boxSizing: 'border-box' }}
                />
              </div>
              <div>
                <label htmlFor={endId} style={{ display: 'block', fontSize: '0.85rem', marginBottom: '4px' }}>{t('logs.timepicker.end')}</label>
                <input id={endId} 
                  type="datetime-local" 
                  value={customEnd}
                  onChange={(e) => setCustomEnd(e.target.value)}
                  style={{ width: '100%', padding: '8px', background: '#ffffff', border: '1px solid var(--border-color)', borderRadius: '4px', color: 'var(--text-primary)', boxSizing: 'border-box' }}
                />
              </div>
              {customError && (
                <p role="alert" style={{ margin: '8px 0 0', color: 'var(--accent-red)', fontSize: '0.85rem' }}>{customError}</p>
              )}
              <button 
                onClick={applyCustom}
                style={{
                  width: '100%', padding: '8px', background: 'var(--accent-blue)', 
                  border: 'none', borderRadius: '4px', color: 'var(--text-primary)', 
                  fontWeight: 'bold', cursor: 'pointer', marginTop: '8px'
                }}
              >
                {t('logs.timepicker.apply')}
              </button>
            </div>
          </div>

        </div>
      )}
    </div>
  );
};

export default GlobalTimePicker;
