import { useState, useRef, useEffect, useId } from 'react';
import { X, Search, Hash, Tag, FolderTree } from 'lucide-react';
import UserAvatar from './UserAvatar';
import { useLocale } from '../i18n/LocaleContext.jsx';

const GlobalTagSelector = ({ availableTags, selectedTags, setSelectedTags }) => {
  const { t } = useLocale();
  const [searchTerm, setSearchTerm] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const listboxId = useId();
  const containerRef = useRef(null);
  const inputRef = useRef(null);

  const typeOrder = { 'user': 1, 'role': 2, 'category': 3, 'channel': 4 };

  const filteredTags = availableTags.filter(t => 
    !selectedTags.find(st => st.id === t.id && st.type === t.type) &&
    ((t.name && t.name.toLowerCase().includes(searchTerm.toLowerCase())) || 
     (t.id && t.id.includes(searchTerm)))
  ).sort((a, b) => typeOrder[a.type] - typeOrder[b.type] || (a.name || '').localeCompare(b.name || '')).slice(0, 15);

  const handleSelect = (tag) => {
    setSelectedTags(prev => [...prev, tag]);
    setSearchTerm('');
    setIsOpen(false);
    setActiveIndex(-1);
    // Listbox unmounts on select; the input itself stays mounted, but a
    // mouse click on an option can drop focus to <body> — restore it.
    inputRef.current?.focus?.();
  };

  const onInputKeyDown = (e) => {
    if (e.key === 'Escape') { setIsOpen(false); setActiveIndex(-1); return; }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!filteredTags.length) return;
      setIsOpen(true);
      setActiveIndex((i) => e.key === 'ArrowDown'
        ? (i + 1) % filteredTags.length
        : (i <= 0 ? filteredTags.length - 1 : i - 1));
    } else if (e.key === 'Enter' && isOpen && activeIndex >= 0 && filteredTags[activeIndex]) {
      e.preventDefault();
      handleSelect(filteredTags[activeIndex]);
    }
  };

  const handleRemove = (tagToRemove) => {
    setSelectedTags(prev => prev.filter(t => !(t.id === tagToRemove.id && t.type === tagToRemove.type)));
  };

  // Keep the active descendant visible in the 200px listbox.
  const activeTag = activeIndex >= 0 ? filteredTags[activeIndex] : null;
  useEffect(() => {
    if (!isOpen || !activeTag) return;
    document.getElementById(`${listboxId}-${activeTag.type}-${activeTag.id}`)?.scrollIntoView?.({ block: 'nearest' });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isOpen, activeTag?.id, activeTag?.type, listboxId]);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const getTagColor = (type) => {
    if (type === 'user') return { bg: 'rgba(16, 185, 129, 0.2)', border: 'rgba(16, 185, 129, 0.5)', text: 'var(--accent-green)' };
    if (type === 'role') return { bg: 'rgba(244, 63, 94, 0.2)', border: 'rgba(244, 63, 94, 0.5)', text: 'var(--accent-red)' };
    if (type === 'category') return { bg: 'rgba(168, 85, 247, 0.2)', border: 'rgba(168, 85, 247, 0.5)', text: '#a855f7' };
    if (type === 'channel') return { bg: 'rgba(59, 130, 246, 0.2)', border: 'rgba(59, 130, 246, 0.5)', text: 'var(--accent-steel)' };
    return { bg: 'rgba(17, 21, 8, 0.2)', border: 'rgba(17, 21, 8, 0.5)', text: 'var(--text-primary)' };
  };

  const getIcon = (type, url, id) => {
    if (type === 'user') return <UserAvatar src={url} userId={id} size={16} alt="" />;
    if (type === 'role') return <Tag size={14} />;
    if (type === 'category') return <FolderTree size={14} />;
    if (type === 'channel') return <Hash size={14} />;
    return null;
  };

  return (
    <div style={{ marginTop: 'auto', display: 'flex', flexDirection: 'column', gap: '8px' }} ref={containerRef}>
      
      {/* Seçili Kapsüller */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
        {selectedTags.map((t, idx) => {
          const colors = getTagColor(t.type);
          return (
            <div key={idx} style={{ 
              display: 'flex', alignItems: 'center', gap: '6px', 
              background: colors.bg, border: `1px solid ${colors.border}`, 
              padding: '4px 8px', borderRadius: '16px', fontSize: '0.85rem', color: 'var(--text-primary)' 
            }}>
              {getIcon(t.type, t.avatar_url, t.id)}
              <span>{t.name || t.id}</span>
              <X size={14} style={{ cursor: 'pointer', color: '#ff4d4f', marginLeft: '4px' }} onClick={() => handleRemove(t)} />
            </div>
          )
        })}
      </div>

      <div style={{ position: 'relative' }}>
        <div style={{ position: 'relative', display: 'flex', alignItems: 'center' }}>
          <Search size={16} color="#7d8a68" style={{ position: 'absolute', left: '10px' }} />
          <input
            ref={inputRef}
            type="text"
            role="combobox"
            aria-label={t('logs.tag_selector.search_placeholder')}
            aria-expanded={isOpen && !!searchTerm && filteredTags.length > 0}
            aria-controls={listboxId}
            aria-activedescendant={activeIndex >= 0 && filteredTags[activeIndex] ? `${listboxId}-${filteredTags[activeIndex].type}-${filteredTags[activeIndex].id}` : undefined}
            aria-autocomplete="list"
            placeholder={t('logs.tag_selector.search_placeholder')}
            value={searchTerm}
            onChange={(e) => { setSearchTerm(e.target.value); setIsOpen(true); setActiveIndex(-1); }}
            onKeyDown={onInputKeyDown}
            onFocus={() => setIsOpen(true)}
            style={{ 
              width: '100%', padding: '10px 10px 10px 32px', borderRadius: '8px', 
              background: '#ffffff', border: '1px solid rgba(17,21,8,0.1)', 
              color: 'var(--text-primary)', outline: 'none', transition: 'border 0.2s'
            }} 
          />
        </div>

        {isOpen && searchTerm && filteredTags.length > 0 && (
          <div role="listbox" id={listboxId} style={{
            position: 'absolute', bottom: '100%', left: 0, width: '100%', marginBottom: '4px',
            background: '#1f2937', border: '1px solid rgba(17,21,8,0.1)', borderRadius: '8px', 
            maxHeight: '200px', overflowY: 'auto', zIndex: 100, boxShadow: '0 -4px 10px rgba(17,21,8,0.18)'
          }}>
            {filteredTags.map((t, idx) => {
              const colors = getTagColor(t.type);
              return (
                <div
                  key={idx}
                  role="option"
                  id={`${listboxId}-${t.type}-${t.id}`}
                  aria-selected={idx === activeIndex}
                  onClick={() => handleSelect(t)}
                  style={{
                    display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px',
                    cursor: 'pointer', borderBottom: '1px solid rgba(17,21,8,0.05)',
                    background: idx === activeIndex ? 'rgba(17,21,8,0.12)' : 'transparent'
                  }}
                  onMouseOver={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.1)'}
                  onMouseOut={(e) => e.currentTarget.style.background = idx === activeIndex ? 'rgba(17,21,8,0.12)' : 'transparent'}
                >
                  <div style={{ color: colors.text, display: 'flex', alignItems: 'center' }}>
                    {getIcon(t.type, t.avatar_url, t.id)}
                  </div>
                  <span style={{ fontSize: '0.9rem', color: '#e5e7eb' }}>
                    {t.name || t.id}
                  </span>
                  <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginLeft: 'auto', textTransform: 'uppercase' }}>
                    {t.type}
                  </span>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default GlobalTagSelector;
