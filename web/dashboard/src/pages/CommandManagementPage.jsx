import React, { useState, useEffect, useContext, useRef, useId } from 'react';
import axios from 'axios';
import { motion, AnimatePresence } from 'framer-motion';
import { Command, Shield, Plus, X, Loader, Search, Hash, ChevronDown, ChevronRight } from 'lucide-react';
import { API_BASE_URL } from '../config';
import { GuildContext } from '../GuildContext';
import { getRequestError } from '../utils/apiError';
import { useLocale } from '../i18n/LocaleContext.jsx';
import './CommandManagement.css';

// ── Role Search & Dropdown Component ──
const RoleSearch = ({ roles = [], onSelect, placeholder, disabled, currentRoles = [] }) => {
  const { t } = useLocale();
  const [query, setQuery] = useState('');
  const [showDropdown, setShowDropdown] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const listboxId = useId();
  const dropdownRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Filter available roles excluding already selected roles and matching query
  const availableRoles = (roles || []).filter(r => {
    const roleId = String(r.id || r.role_id);
    if (currentRoles.map(String).includes(roleId)) return false;
    const name = r.name || r.role_name || '';
    if (!query.trim()) return true;
    return name.toLowerCase().includes(query.toLowerCase());
  });

  const selectRole = (role) => {
    const roleId = String(role.id || role.role_id);
    onSelect(roleId, role.name || role.role_name);
    setQuery(''); setShowDropdown(false); setActiveIndex(-1);
    // Dropdown unmounts on select; the input stays mounted, but a mouse
    // click on an option can drop focus to <body> — restore it.
    inputRef.current?.focus?.();
  };
  const onInputKeyDown = (e) => {
    if (e.key === 'Escape') { setShowDropdown(false); setActiveIndex(-1); return; }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!availableRoles.length) return;
      setShowDropdown(true);
      setActiveIndex((i) => e.key === 'ArrowDown' ? (i + 1) % availableRoles.length : (i <= 0 ? availableRoles.length - 1 : i - 1));
    } else if (e.key === 'Enter' && showDropdown && activeIndex >= 0 && availableRoles[activeIndex]) {
      e.preventDefault(); selectRole(availableRoles[activeIndex]);
    }
  };

  // Keep the active descendant visible in the 180px listbox.
  const activeRole = activeIndex >= 0 ? availableRoles[activeIndex] : null;
  const activeRoleId = activeRole ? String(activeRole.id || activeRole.role_id) : null;
  useEffect(() => {
    if (!showDropdown || !activeRoleId) return;
    document.getElementById(`${listboxId}-${activeRoleId}`)?.scrollIntoView?.({ block: 'nearest' });
  }, [showDropdown, activeRoleId, listboxId]);

  return (
    <div ref={dropdownRef} style={{ position: 'relative', width: '100%' }}>
      <Search size={14} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
      <input
        ref={inputRef}
        disabled={disabled}
        role="combobox"
        aria-label={placeholder || t('pages.commandmgmt.role_search_placeholder')}
        aria-expanded={showDropdown && !disabled}
        aria-controls={listboxId}
        aria-activedescendant={activeIndex >= 0 && availableRoles[activeIndex] ? `${listboxId}-${String(availableRoles[activeIndex].id || availableRoles[activeIndex].role_id)}` : undefined}
        aria-autocomplete="list"
        value={query}
        onKeyDown={onInputKeyDown}
        onChange={e => {
          setQuery(e.target.value);
          setShowDropdown(true);
          setActiveIndex(-1);
        }}
        onFocus={() => setShowDropdown(true)}
        onClick={() => setShowDropdown(true)}
        placeholder={placeholder || t('pages.commandmgmt.role_search_placeholder')}
        style={{
          width: '100%', padding: '8px 30px 8px 32px',
          background: '#ffffff', border: '1px solid var(--panel-border)',
          color: 'var(--text-primary)', borderRadius: '8px', outline: 'none', fontSize: '0.85rem',
          cursor: disabled ? 'not-allowed' : 'text'
        }}
      />
      <ChevronDown 
        size={14} 
        style={{ 
          position: 'absolute', right: '10px', top: '50%', transform: `translateY(-50%) ${showDropdown ? 'rotate(180deg)' : ''}`, 
          color: 'var(--text-secondary)', cursor: 'pointer', transition: 'transform 0.2s' 
        }}
        onClick={() => !disabled && setShowDropdown(!showDropdown)}
      />

      <AnimatePresence>
        {showDropdown && !disabled && (
          <motion.div
            initial={{ opacity: 0, y: -5 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -5 }}
            transition={{ duration: 0.15 }}
            style={{
              position: 'absolute', zIndex: 100, width: '100%', marginTop: '4px',
              background: 'var(--panel-bg)', border: '1px solid var(--panel-border)',
              borderRadius: '8px', overflow: 'hidden', boxShadow: '0 8px 24px rgba(0,0,0,0.6)'
            }}
          >
            <div role="listbox" id={listboxId} style={{ maxHeight: '180px', overflowY: 'auto' }}>
              {availableRoles.length === 0 ? (
                <div style={{ padding: '10px 12px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                  {roles.length === 0 ? t('pages.commandmgmt.roles_loading_or_not_found') : t('pages.commandmgmt.no_matching_role')}
                </div>
              ) : (
                availableRoles.map((role, idx) => {
                  const roleId = String(role.id || role.role_id);
                  const roleName = role.name || role.role_name;
                  const roleColor = role.color || role.role_color;
                  return (
                    <div
                      key={roleId}
                      role="option"
                      id={`${listboxId}-${roleId}`}
                      aria-selected={idx === activeIndex}
                      onClick={() => selectRole(role)}
                      style={{
                        padding: '8px 12px', display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                        cursor: 'pointer', borderBottom: '1px solid rgba(17,21,8,0.03)', color: 'var(--text-primary)', fontSize: '0.85rem',
                        background: idx === activeIndex ? 'rgba(17,21,8,0.1)' : 'transparent'
                      }}
                      onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.08)'}
                      onMouseLeave={(e) => e.currentTarget.style.background = idx === activeIndex ? 'rgba(17,21,8,0.1)' : 'transparent'}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div style={{ 
                          width: '10px', height: '10px', borderRadius: '50%', 
                          background: roleColor ? `#${roleColor.toString(16).padStart(6, '0')}` : '#4D7C0F',
                          flexShrink: 0
                        }} />
                        <span>{roleName}</span>
                      </div>
                      <Plus size={14} style={{ color: 'var(--color-cyan)', opacity: 0.7 }} />
                    </div>
                  );
                })
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

const CommandManagementPage = () => {
  const { t } = useLocale();
  const { activeGuildId, guildPermission, guildPermissionLoading } = useContext(GuildContext);
  const canWrite = !guildPermissionLoading && guildPermission !== 'read';
  const [categories, setCategories] = useState({});
  const [activeCategory, setActiveCategory] = useState(null);
  const [globalSearch, setGlobalSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState(null);
  const [saveError, setSaveError] = useState('');
  const [guildRoles, setGuildRoles] = useState([]);
  const [roleCache, setRoleCache] = useState({});
  const [roleColorCache, setRoleColorCache] = useState({});

  const fetchCommandPerms = async () => {
    setLoading(true);
    setSaveError('');
    try {
      if (!activeGuildId) return;

      // Hem komut izinlerini hem de Discord rollerini eşzamanlı çek
      let rolesFetchFailed = false;
      const [cmdRes, rolesRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/commands/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`).catch(async () => {
          return axios.get(`${API_BASE_URL}/roles/${activeGuildId}`).catch((rolesErr) => {
            rolesFetchFailed = true;
            console.error('Discord rolleri çekilemedi:', rolesErr);
            return { data: { roles: [] } };
          });
        })
      ]);
      if (rolesFetchFailed) {
        setSaveError(t('pages.commandmgmt.roles_fetch_failed'));
      }

      const rawRoles = Array.isArray(rolesRes.data)
        ? rolesRes.data
        : (rolesRes.data?.roles || []);
      const formattedRoles = rawRoles.map(r => ({
        id: String(r.id || r.role_id),
        name: r.name || r.role_name || String(r.id || r.role_id),
        color: r.color || r.role_color || 0
      }));
      setGuildRoles(formattedRoles);

      const nameCache = {};
      const colorCache = {};
      formattedRoles.forEach(r => {
        nameCache[r.id] = r.name;
        colorCache[r.id] = r.color;
      });
      setRoleCache(nameCache);
      setRoleColorCache(colorCache);

      const perms = cmdRes.data.permissions || [];
      const catsData = cmdRes.data.categories || {};
      
      const mergedCats = {};
      let hasRolesParseError = false;
      for (const [catName, cmdList] of Object.entries(catsData)) {
        mergedCats[catName] = cmdList.map(cmd => {
          const dbPerm = perms.find(p => p.command_name === cmd.name);
          let parsedRoles = [];
          let rolesParseError = false;
          if (dbPerm && dbPerm.allowed_roles && dbPerm.allowed_roles !== '[]') {
            try {
              parsedRoles = typeof dbPerm.allowed_roles === 'string'
                ? JSON.parse(dbPerm.allowed_roles)
                : dbPerm.allowed_roles;
              if (!Array.isArray(parsedRoles)) {
                parsedRoles = [];
                rolesParseError = true;
              }
            } catch (parseErr) {
              console.error(`Error parsing roles for ${cmd.name}:`, parseErr);
              rolesParseError = true;
            }
          }
          if (rolesParseError) hasRolesParseError = true;
          return {
            ...cmd,
            is_enabled: dbPerm ? (dbPerm.is_enabled === 1) : true,
            allowed_roles: parsedRoles.map(String),
            // Parse edilemeyen roller [] olarak görünür; bu işaret updateCommandAPI'da
            // boş listeyle yazmayı engeller (yoksa mevcut rol kısıtı sessizce silinir).
            ...(rolesParseError ? { roles_parse_error: true } : {})
          };
        });
      }
      if (hasRolesParseError) {
        setSaveError(t('pages.commandmgmt.roles_parse_error'));
      }
      
      setCategories(mergedCats);
      const catNames = Object.keys(mergedCats);
      if (catNames.length > 0) {
        setActiveCategory(prev => prev && catNames.includes(prev) ? prev : catNames[0]);
      }
    } catch (err) {
      console.error('Komut izinleri çekilemedi:', err);
      setSaveError(getRequestError(err, t('pages.commandmgmt.commands_fetch_failed')));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
    fetchCommandPerms();
  }, [activeGuildId]);

  // Başarıda true döner; hatada kullanıcıya görünür mesaj + false (çağıran
  // optimistic state'i geri alır).
  const updateCommandAPI = async (cmdToUpdate) => {
    if (cmdToUpdate?.roles_parse_error) {
      // Boş [] listesiyle POST etme: okunamayan rol kısıtı DB'de sessizce silinmesin.
      setSaveError(t('pages.commandmgmt.roles_parse_error'));
      return false;
    }
    setSavingId(cmdToUpdate.name);
    setSaveError('');
    try {
      await axios.post(`${API_BASE_URL}/commands/${activeGuildId}`, {
        command_name: cmdToUpdate.name,
        is_enabled: cmdToUpdate.is_enabled ? 1 : 0,
        allowed_roles: JSON.stringify(cmdToUpdate.allowed_roles)
      });
      return true;
    } catch (err) {
      console.error('Komut güncellenemedi:', err);
      setSaveError(getRequestError(err, t('pages.commandmgmt.command_update_failed')));
      return false;
    } finally {
      setSavingId(null);
    }
  };

  // Optimistic UI geri alma: tek komutu / tüm kategoriyi önceki değerine döndür
  const revertCommand = (catName, prevCmd) => {
    setCategories(prev => {
      if (!prev[catName]) return prev;
      return {
        ...prev,
        [catName]: prev[catName].map(c => c.name === prevCmd.name
          ? { ...c, is_enabled: prevCmd.is_enabled, allowed_roles: prevCmd.allowed_roles }
          : c)
      };
    });
  };

  const revertCategory = (catName, prevCmds) => {
    setCategories(prev => prev[catName] ? { ...prev, [catName]: prevCmds } : prev);
  };

  const toggleCommand = (catName, cmdName) => {
    if (!canWrite) return;
    const prevCmd = (categories[catName] || []).find(c => c.name === cmdName);
    if (!prevCmd) return;
    const updatedCats = { ...categories };
    const updatedList = updatedCats[catName].map(c => {
      if (c.name === cmdName) {
        const newCmd = { ...c, is_enabled: !c.is_enabled };
        updateCommandAPI(newCmd).then(ok => { if (!ok) revertCommand(catName, prevCmd); });
        return newCmd;
      }
      return c;
    });
    updatedCats[catName] = updatedList;
    setCategories(updatedCats);
  };

  const toggleMasterCategory = async (catName) => {
    if (!canWrite) return;
    const cmds = categories[catName];
    if (!cmds || cmds.length === 0) return;
    
    const allEnabled = cmds.every(c => c.is_enabled);
    const targetState = !allEnabled;
    
    setSavingId(`master-${catName}`);
    setSaveError('');
    const prevCmds = cmds;
    
    const updatedCats = { ...categories };
    updatedCats[catName] = cmds.map(c => ({ ...c, is_enabled: targetState }));
    setCategories(updatedCats);
    
    const cmdNames = cmds.map(c => c.name);
    try {
      await axios.post(`${API_BASE_URL}/commands/category/${activeGuildId}`, {
        commands: cmdNames,
        is_enabled: targetState ? 1 : 0
      });
    } catch (err) {
      console.error(err);
      setSaveError(getRequestError(err, t('pages.commandmgmt.category_bulk_update_failed')));
      revertCategory(catName, prevCmds);
    } finally {
      setSavingId(null);
    }
  };

  const addRoleToCommand = (catName, cmdName, roleId, roleName) => {
    if (!canWrite) return;
    if (!roleId) return;
    const strRoleId = String(roleId);
    if (roleName) setRoleCache(prev => ({ ...prev, [strRoleId]: roleName }));

    const prevCmd = (categories[catName] || []).find(c => c.name === cmdName);
    const updatedCats = { ...categories };
    updatedCats[catName] = updatedCats[catName].map(c => {
      if (c.name === cmdName) {
        if (!c.allowed_roles.includes(strRoleId)) {
          const newCmd = { ...c, allowed_roles: [...c.allowed_roles, strRoleId] };
          updateCommandAPI(newCmd).then(ok => { if (!ok && prevCmd) revertCommand(catName, prevCmd); });
          return newCmd;
        }
      }
      return c;
    });
    setCategories(updatedCats);
  };

  const removeRoleFromCommand = (catName, cmdName, roleId) => {
    if (!canWrite) return;
    const strRoleId = String(roleId);
    const prevCmd = (categories[catName] || []).find(c => c.name === cmdName);
    const updatedCats = { ...categories };
    updatedCats[catName] = updatedCats[catName].map(c => {
      if (c.name === cmdName) {
        const newCmd = { ...c, allowed_roles: c.allowed_roles.filter(id => id !== strRoleId) };
        updateCommandAPI(newCmd).then(ok => { if (!ok && prevCmd) revertCommand(catName, prevCmd); });
        return newCmd;
      }
      return c;
    });
    setCategories(updatedCats);
  };

  const addRoleToCategory = async (catName, roleId, roleName) => {
    if (!roleId) return;
    const strRoleId = String(roleId);
    if (roleName) setRoleCache(prev => ({ ...prev, [strRoleId]: roleName }));
    
    setSavingId(`catRole-${catName}`);
    setSaveError('');
    const prevCmds = categories[catName];
    const cmds = categories[catName];
    const cmdNames = cmds.map(c => c.name);
    
    const updatedCats = { ...categories };
    updatedCats[catName] = cmds.map(c => {
      if (!c.allowed_roles.includes(strRoleId)) {
        return { ...c, allowed_roles: [...c.allowed_roles, strRoleId] };
      }
      return c;
    });
    setCategories(updatedCats);

    try {
      await axios.post(`${API_BASE_URL}/commands/category/${activeGuildId}/roles`, {
        commands: cmdNames,
        role_id: strRoleId
      });
    } catch (err) {
      console.error(err);
      setSaveError(getRequestError(err, t('pages.commandmgmt.category_role_add_failed')));
      revertCategory(catName, prevCmds);
    } finally {
      setSavingId(null);
    }
  };


  const categoryNames = Object.keys(categories);
  
  const getFilteredCommands = () => {
    if (!activeCategory || !categories[activeCategory]) return [];
    let cmds = categories[activeCategory];
    if (globalSearch.trim() !== '') {
      const q = globalSearch.toLowerCase();
      cmds = cmds.filter(c => c.name.toLowerCase().includes(q) || (c.desc && c.desc.toLowerCase().includes(q)));
    }
    return cmds;
  };

  const categoryRoles = React.useMemo(() => {
    if (!activeCategory || !categories[activeCategory]) return [];
    const rolesSet = new Set();
    categories[activeCategory].forEach(cmd => {
      (cmd.allowed_roles || []).forEach(r => rolesSet.add(r));
    });
    return Array.from(rolesSet);
  }, [activeCategory, categories]);

  const activeCommands = getFilteredCommands();
  const allEnabled = activeCategory && categories[activeCategory] && categories[activeCategory].length > 0 && categories[activeCategory].every(c => c.is_enabled);

  if (loading) {
    return (
      <div style={{ padding: '32px', color: 'var(--text-secondary)', display: 'flex', alignItems: 'center', gap: '12px' }}>
        <Loader size={20} style={{ animation: 'spin 1s linear infinite', color: 'var(--color-cyan)' }} />
        <span>{t('pages.commandmgmt.loading')}</span>
      </div>
    );
  }

  return (
    <div className="cmd-page" style={{ padding: '32px', height: '100%', overflowY: 'auto' }}>
      {saveError && (
        <div style={{ padding: '12px 16px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {saveError}
        </div>
      )}
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '32px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Command size={32} color="var(--color-cyan)" /> {t('pages.commandmgmt.title')}
          </h1>
          <p className="cmdmgmt-intro" style={{ color: 'var(--text-secondary)', marginTop: '8px' }}>
            {t('pages.commandmgmt.subtitle')}
          </p>
        </div>
        <div style={{ position: 'relative', width: '260px' }}>
          <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
          <input 
            type="text" 
            aria-label={t('pages.commandmgmt.search_placeholder')}
            placeholder={t('pages.commandmgmt.search_placeholder')} 
            value={globalSearch}
            onChange={(e) => setGlobalSearch(e.target.value)}
            style={{
              width: '100%', padding: '10px 12px 10px 36px',
              background: '#ffffff', border: '1px solid var(--panel-border)',
              color: 'var(--text-primary)', borderRadius: '8px', outline: 'none'
            }}
          />
        </div>
      </header>

      {/* Tabs */}
      <div className="cmd-category-rail" style={{ display: 'flex', gap: '12px', overflowX: 'auto', paddingBottom: '12px', marginBottom: '24px', borderBottom: '1px solid var(--panel-border)' }}>
        {categoryNames.map(cat => (
          <button
            key={cat}
            aria-pressed={activeCategory === cat}
            onClick={() => { setActiveCategory(cat); setGlobalSearch(''); }}
            style={{
              background: activeCategory === cat ? 'rgba(0, 210, 255, 0.1)' : 'transparent',
              color: activeCategory === cat ? 'var(--color-cyan)' : 'var(--text-secondary)',
              border: `1px solid ${activeCategory === cat ? 'var(--color-cyan)' : 'transparent'}`,
              padding: '8px 16px',
              borderRadius: '99px',
              fontWeight: 600,
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              whiteSpace: 'nowrap',
              transition: 'all 0.2s'
            }}
          >
            <Hash size={16} />
            {cat}
            <ChevronRight size={14} aria-hidden="true" style={{ opacity: 0.7 }} />
            <span style={{ 
              background: activeCategory === cat ? 'var(--color-cyan)' : 'rgba(17,21,8,0.1)', 
              color: activeCategory === cat ? '#000' : 'var(--text-secondary)', 
              padding: '2px 8px', borderRadius: '12px', fontSize: '0.75rem' 
            }}>
              {categories[cat].length}
            </span>
          </button>
        ))}
      </div>

      {activeCategory && (
        <>
          {!canWrite && (<p id="cmdmgmt-readonly-note" style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '16px' }}>{t('settings.page.save_reason_read_only')}</p>)}
          <div className="glass-panel" style={{ padding: '24px', borderRadius: '16px', marginBottom: '24px', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
            <div>
              <h2 style={{ fontSize: '1.2rem', color: 'var(--text-primary)', marginBottom: '8px' }}>{t('pages.commandmgmt.category_options', { category: activeCategory })}</h2>
              <div style={{ display: 'flex', gap: '12px', alignItems: 'center', flexWrap: 'wrap' }}>
                <div style={{ width: '260px' }}>
                  <RoleSearch 
                    placeholder={t('pages.commandmgmt.category_role_placeholder')} 
                    roles={guildRoles}
                    currentRoles={categoryRoles}
                    onSelect={(rId, rName) => addRoleToCategory(activeCategory, rId, rName)}
                    disabled={!canWrite}
                  />
                </div>
                {savingId === `catRole-${activeCategory}` && <Loader size={16} style={{ animation: 'spin 1s linear infinite', color: 'var(--color-cyan)' }} />}
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                {allEnabled ? t('pages.commandmgmt.category_close_label') : t('pages.commandmgmt.category_open_label')}
              </span>
              <div
                role="switch"
                aria-checked={allEnabled}
                aria-label={allEnabled ? t('pages.commandmgmt.category_close_aria') : t('pages.commandmgmt.category_open_aria')}
                aria-describedby={!canWrite ? 'cmdmgmt-readonly-note' : undefined}
                aria-disabled={!canWrite}
                title={!canWrite ? t('settings.page.save_reason_read_only') : undefined}
                tabIndex={!canWrite ? -1 : 0}
                onKeyDown={(e) => { if ((e.key === 'Enter' || e.key === ' ') && canWrite) { e.preventDefault(); toggleMasterCategory(activeCategory); } }}
                className={`toggle-switch ${allEnabled ? 'on' : ''} ${!canWrite ? 'disabled' : ''}`}
                onClick={() => toggleMasterCategory(activeCategory)}
                style={{ cursor: !canWrite ? 'not-allowed' : 'pointer', opacity: !canWrite ? 0.6 : 1 }}
              >
                <motion.div
                  layout
                  transition={{ type: "spring", stiffness: 500, damping: 30 }}
                  className="toggle-thumb"
                  animate={{ x: allEnabled ? 20 : 0 }}
                />
              </div>
            </div>
          </div>

          <div className="cmd-grid" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(min(320px, 100%), 1fr))', gap: '20px' }}>
            <AnimatePresence>
              {activeCommands.map(cmd => (
                <motion.div 
                  key={cmd.name}
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: cmd.is_enabled ? 1 : 0.78, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.95 }}
                  className={`glass-panel ${cmd.is_enabled ? '' : 'cmd-card-disabled'}`}
                  style={{ 
                    padding: '20px', borderRadius: '12px', display: 'flex', flexDirection: 'column', gap: '16px',
                    border: `1px solid ${cmd.is_enabled ? 'var(--panel-border)' : 'rgba(239, 68, 68, 0.2)'}`
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '4px' }}>f.{cmd.name}</div>
                      <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{cmd.desc || t('pages.commandmgmt.no_description')}</div>
                    </div>
                    <div className="cmdmgmt-toggle-stack">
                    <span className={`cmdmgmt-state-label ${cmd.is_enabled ? 'is-on' : 'is-off'}`}>
                      {cmd.is_enabled ? t('pages.commandmgmt.state_on') : t('pages.commandmgmt.state_off')}
                    </span>
                    <div
                      role="switch"
                      aria-checked={!!cmd.is_enabled}
                      aria-label={cmd.is_enabled ? t('pages.commandmgmt.command_close_aria', { name: cmd.name }) : t('pages.commandmgmt.command_open_aria', { name: cmd.name })}
                      aria-describedby={!canWrite ? 'cmdmgmt-readonly-note' : undefined}
                      aria-disabled={!canWrite}
                      title={!canWrite ? t('settings.page.save_reason_read_only') : undefined}
                      tabIndex={!canWrite ? -1 : 0}
                      onKeyDown={(e) => { if ((e.key === 'Enter' || e.key === ' ') && canWrite) { e.preventDefault(); toggleCommand(activeCategory, cmd.name); } }}
                      className={`toggle-switch ${cmd.is_enabled ? 'on' : ''} ${!canWrite ? 'disabled' : ''}`}
                      onClick={() => toggleCommand(activeCategory, cmd.name)}
                      style={{ cursor: !canWrite ? 'not-allowed' : 'pointer', opacity: !canWrite ? 0.6 : 1 }}
                    >
                      <motion.div
                        layout
                        transition={{ type: "spring", stiffness: 500, damping: 30 }}
                        className="toggle-thumb"
                        animate={{ x: cmd.is_enabled ? 20 : 0 }}
                      />
                    </div>
                    </div>
                  </div>

                  <div style={{ borderTop: '1px solid rgba(17,21,8,0.05)', paddingTop: '16px' }}>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Shield size={14} /> {t('pages.commandmgmt.access_roles')}
                    </div>
                    
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px', marginBottom: '12px' }}>
                      {cmd.allowed_roles.map(roleId => {
                        const roleName = roleCache[roleId] || roleId;
                        const roleColor = roleColorCache[roleId] ? `#${roleColorCache[roleId].toString(16).padStart(6, '0')}` : '#4D7C0F';
                        return (
                          <div key={roleId} style={{ 
                            background: '#ffffff', border: '1px solid var(--panel-border)', padding: '4px 10px',
                            borderRadius: '6px', fontSize: '0.78rem', color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px'
                          }}>
                            <div style={{ width: '8px', height: '8px', borderRadius: '50%', backgroundColor: roleColor }} />
                            <span>{roleName}</span>
                            {canWrite && (
                              <X 
                                size={13} 
                                style={{ cursor: 'pointer', color: 'var(--text-muted)', marginLeft: '2px' }} 
                                onClick={() => removeRoleFromCommand(activeCategory, cmd.name, roleId)} 
                                title={t('pages.commandmgmt.remove_role_title')}
                              />
                            )}
                          </div>
                        );
                      })}
                      {cmd.allowed_roles.length === 0 && (
                        <span style={{
                          padding: '4px 10px', 
                          background: cmd.default_access === 'owner' ? 'rgba(234, 179, 8, 0.1)' : 'rgba(16, 185, 129, 0.1)',
                          color: cmd.default_access === 'owner' ? 'var(--accent-yellow)' : 'var(--color-cyan)',
                          borderRadius: '6px', fontSize: '0.75rem', fontWeight: 600
                        }}>
                          {cmd.default_access === 'owner' ? t('pages.commandmgmt.default_owner_only') : t('pages.commandmgmt.default_everyone')}
                        </span>
                      )}
                    </div>

                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <RoleSearch 
                        roles={guildRoles}
                        currentRoles={cmd.allowed_roles}
                        onSelect={(roleId, roleName) => addRoleToCommand(activeCategory, cmd.name, roleId, roleName)} 
                        placeholder={t('pages.commandmgmt.role_placeholder')}
                        disabled={!canWrite || !cmd.is_enabled}
                      />
                      {savingId === cmd.name && <Loader size={14} style={{ animation: 'spin 1s linear infinite', color: 'var(--color-cyan)', flexShrink: 0 }} />}
                    </div>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>
            
            {activeCommands.length === 0 && (
              <div className="cmdmgmt-empty" style={{ gridColumn: '1 / -1', textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                {globalSearch.trim()
                  ? t('pages.commandmgmt.no_search_results', { query: globalSearch.trim() })
                  : t('pages.commandmgmt.no_commands_found')}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};

export default CommandManagementPage;
