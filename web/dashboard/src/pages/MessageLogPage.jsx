import React, { useState, useEffect } from 'react';
import { MessageSquare, ChevronDown, ChevronRight } from 'lucide-react';
import LogPageLayout from '../components/LogPageLayout';
import UserAvatar from '../components/UserAvatar';
import { useLogFilter } from '../hooks/useLogFilter';
import { getPercent, formatTime } from '../utils/time';

const EVENT_OPTIONS = [
  { value: 'msg_delete', label: 'Silinen Mesajlar', color: 'var(--accent-red)' },
  { value: 'msg_edit', label: 'Düzenlenen Mesajlar', color: '#f97316' }
];

const MessageLogPage = ({ logs, viewWindow, setViewWindow, globalRange, selectedTags, onUserClick }) => {
  const [selectedEvents, setSelectedEvents] = useState(['msg_delete', 'msg_edit']);
  const [expandedCategories, setExpandedCategories] = useState({});

  const { parsed } = useLogFilter(logs, {
      typeFilter: (log, type) => type.startsWith('msg_'),
      eventMatcher: (log, type, selected) => selected.includes(type),
      selectedEvents,
      selectedTags,
      reducer: (filteredLogs) => {
          const categories = {};
          filteredLogs.forEach(log => {
              const cId = log.channel_id || "Bilinmeyen Kanal";
              const cName = log.channel_name || cId;
              const catName = log.category_name || "Genel Kanallar";

              if (!categories[catName]) categories[catName] = {};
              if (!categories[catName][cId]) categories[catName][cId] = { id: cId, name: cName, events: [] };
              categories[catName][cId].events.push(log);
          });
          return categories;
      }
  });

  // İlk kategori geldiğinde otomatik aç — sadece henüz hiç açılmamışsa
  useEffect(() => {
    const keys = Object.keys(parsed);
    if (keys.length > 0) {
      setExpandedCategories(prev => {
        // Eğer hiç açık kategori yoksa ilkini aç
        const anyOpen = Object.values(prev).some(Boolean);
        if (!anyOpen) {
          return { [keys[0]]: true };
        }
        return prev;
      });
    }
  }, [parsed]);

  const toggleCategory = (cat) => {
    setExpandedCategories(prev => ({ ...prev, [cat]: !prev[cat] }));
  };

  const timeMin = viewWindow ? viewWindow[0] : 0;
  const timeMax = viewWindow ? viewWindow[1] : 0;
  const hasAnyData = Object.keys(parsed).length > 0;

  return (
    <LogPageLayout
      title="Mesaj Hareketleri"
      icon={<MessageSquare />}
      iconColor="var(--accent-blue)"
      eventOptions={EVENT_OPTIONS}
      selectedEvents={selectedEvents}
      setSelectedEvents={setSelectedEvents}
      viewWindow={viewWindow}
      setViewWindow={setViewWindow}
      globalRange={globalRange}
      hasAnyData={hasAnyData}
      emptyMessage="Seçilen filtrelerde mesaj etkinliği yok."
    >
      {Object.entries(parsed).map(([catName, channels]) => {
        const isExpanded = !!expandedCategories[catName];
        return (
          <div key={catName} style={{ marginBottom: '24px' }}>
            <div
              onClick={() => toggleCategory(catName)}
              style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', background: 'rgba(17,21,8,0.05)', padding: '12px', borderRadius: '8px', marginBottom: '12px' }}
            >
              {isExpanded ? <ChevronDown size={20} /> : <ChevronRight size={20} />}
              <h3 style={{ fontSize: '1.1rem', margin: 0 }}>{catName}</h3>
              <span style={{ marginLeft: 'auto', background: '#eef3dd', padding: '2px 8px', borderRadius: '12px', fontSize: '0.8rem' }}>
                {Object.keys(channels).length} Kanal
              </span>
            </div>

            {isExpanded && Object.values(channels).map(channel => (
              <div key={channel.id} style={{ marginLeft: '24px', marginBottom: '20px' }}>
                <h4 style={{ color: 'var(--text-secondary)', marginBottom: '8px', fontSize: '0.9rem' }}>
                  {channel.name !== channel.id ? `# ${channel.name}` : (channel.id === 'Bilinmeyen Kanal' ? channel.id : (<span className="mono" style={{ color: 'var(--text-muted)', fontSize: '0.85em' }} title={channel.id}>Silinmiş kanal · {channel.id}</span>))}
                </h4>
                
                <div className="timeline-row" style={{ height: '40px', background: '#e9f2d2', borderRadius: '8px', position: 'relative', overflow: 'visible' }}>
                  <div style={{ position: 'absolute', top: '50%', left: 0, width: '100%', height: '2px', background: 'rgba(17,21,8,0.05)', transform: 'translateY(-50%)' }}></div>
                  
                  {channel.events.map((ev, i) => {
                      const pct = getPercent(ev.ts, timeMin, timeMax);
                      if (pct < 0 || pct > 100) return null;
                      
                      const isDelete = ev.event_type === 'msg_delete';
                      const dotColor = isDelete ? 'var(--accent-red)' : '#f97316';
                      
                      return (
                        <div
                            key={i}
                            className="msg-dot"
                            onMouseEnter={(e) => {
                              const tip = e.currentTarget.querySelector('.msg-tooltip');
                              if (!tip) return;
                              const r = e.currentTarget.getBoundingClientRect();
                              const half = 144;
                              const cx = Math.min(Math.max(r.left + r.width / 2, half + 8), window.innerWidth - half - 8);
                              tip.style.left = `${cx - r.left}px`;
                            }}
                            style={{ position: 'absolute', left: `${pct}%`, top: '50%', transform: 'translate(-50%, -50%)', cursor: 'pointer', zIndex: 7 }}
                        >
                            <div style={{width:'14px', height:'14px', background: dotColor, borderRadius:'50%', boxShadow: `0 0 10px ${dotColor}`}}></div>
                            
                            <div className="msg-tooltip" style={{ width: 'min(280px, 92vw)' }}>
                              <div 
                                style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px', borderBottom: '1px solid rgba(17,21,8,0.1)', paddingBottom: '8px', cursor: 'pointer' }}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  if (onUserClick) onUserClick({ id: ev.user_id || ev.username, name: ev.username || ev.user_id || "Bilinmeyen Kullanıcı", avatar_url: ev.avatar_url });
                                }}
                              >
                                <UserAvatar src={ev.avatar_url} userId={ev.user_id} size={24} alt="avatar" />
                                <strong style={{ fontSize: '0.9rem', transition: 'color 0.2s' }} onMouseOver={(e) => e.currentTarget.style.color = 'var(--accent-blue)'} onMouseOut={(e) => e.currentTarget.style.color = 'var(--text-primary)'}>{ev.username || ev.user_id || "Bilinmeyen Kullanıcı"}</strong>
                              </div>
                              <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                                <span style={{ color: dotColor, fontWeight: 'bold' }}>{isDelete ? 'Sildi' : 'Düzenledi'}</span> - {formatTime(ev.ts)}
                              </div>
                              <div style={{ fontSize: '0.85rem', color: 'var(--text-primary)', wordBreak: 'break-word', background: '#e9f2d2', padding: '8px', borderRadius: '6px' }}>
                                {ev.details_obj ? (
                                  ev.event_type === 'msg_delete' || ev.event_type === 'mod_msg_delete' ? (
                                    <>
                                    <div style={{color: 'var(--accent-red)', marginBottom: '4px', opacity: 0.8}}>Silinen İçerik:</div>
                                    <div>{ev.details_obj.content}</div>
                                    {ev.details_obj.mod_username && <div style={{marginTop: '8px', fontSize: '0.8rem', color: 'var(--text-muted)'}}>Silen Yetkili: {ev.details_obj.mod_username}</div>}
                                    </>
                                  ) : (
                                    <>
                                    <div style={{color: 'var(--accent-red)', marginBottom: '4px', textDecoration: 'line-through', opacity: 0.8}}>{ev.details_obj.old_content}</div>
                                    <div style={{color: 'var(--color-cyan)', marginTop: '4px'}}>{ev.details_obj.new_content}</div>
                                    {ev.details_obj.message_url && <a href={ev.details_obj.message_url} target="_blank" rel="noreferrer" style={{color: 'var(--accent-blue)', display: 'block', marginTop: '8px', fontSize: '0.8rem'}}>Mesaja Git</a>}
                                    </>
                                  )
                                ) : (
                                  ev.details || "İçerik bulunamadı"
                                )}
                              </div>
                            </div>
                        </div>
                      )
                  })}
                </div>
              </div>
            ))}
          </div>
        );
      })}
    </LogPageLayout>
  );
};

export default MessageLogPage;
