import { useState, useEffect, useContext, useRef, useId, useCallback } from "react";
import { Shield, Plus, Trash2, User, Users, AlertTriangle, ChevronDown, Check, Search } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";
import axios from "axios";
import UserAvatar from "../components/UserAvatar";
import { API_BASE_URL } from "../config";
import { GuildContext } from "../GuildContext";
import { getRequestError } from "../utils/apiError";
import { useLocale } from '../i18n/LocaleContext.jsx';

// --- Paged member search (flow19) ---
// GET /discord-members/{guild} is paged only when params are present:
// any of q/limit/offset switches the bare legacy array to the envelope
// {members,total,matched,limit,offset,q} (flow15 membersapi). The member
// picker below adopts that envelope with a debounced q and limit/offset
// pages appended (deduped by id); every other consumer of the endpoint
// and the role picker keep the legacy bare-list / client-filter behaviour.
const MEMBER_PAGE_SIZE = 50;
const MEMBER_SEARCH_DEBOUNCE_MS = 250;

const normalizeMembersEnvelope = (data) => {
  if (Array.isArray(data)) {
    return { members: data, matched: data.length, total: data.length };
  }
  if (data && Array.isArray(data.members)) {
    return {
      members: data.members,
      matched: typeof data.matched === "number" ? data.matched : data.members.length,
      total: typeof data.total === "number" ? data.total : data.members.length,
    };
  }
  return { members: [], matched: 0, total: 0 };
};

const dedupeMembersById = (existing, incoming) => {
  const seen = new Set(existing.map((m) => m.id));
  const merged = [...existing];
  for (const member of incoming || []) {
    if (!member || !member.id || seen.has(member.id)) continue;
    seen.add(member.id);
    merged.push(member);
  }
  return merged;
};

// --- Custom Select Component ---
const SearchableSelect = ({ items, type, value, onChange, placeholder, id, onPagedSearch }) => {
  const { t } = useLocale();
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(-1);
  const listboxId = useId();
  const wrapperRef = useRef(null);
  const triggerRef = useRef(null);
  // External <label> is linked by id: htmlFor={id} + aria-labelledby here.
  const labelId = id ? `${id}-label` : undefined;

  // Remote paging applies to the member picker only. Role selects never
  // receive onPagedSearch and keep the client-side filter below exactly.
  const isRemote = type === "user" && typeof onPagedSearch === "function";
  // Rows are tagged with the search callback they were fetched through.
  // The parent callback is rebound per guild (useCallback on
  // activeGuildId), so pages from a previous guild derive to empty here
  // instead of needing a reset effect; stale responses are also dropped
  // by the request-sequence guard below.
  const [remoteState, setRemoteState] = useState({ items: [], search: null });
  const remoteItems = remoteState.search === onPagedSearch ? remoteState.items : [];
  const remoteMatchedRef = useRef(null);
  const remoteOffsetRef = useRef(0);
  const remoteQueryRef = useRef(null);
  const remoteLoadingRef = useRef(false);
  const requestSeqRef = useRef(0);

  // Debounced first page for the current query while the dropdown is open.
  useEffect(() => {
    if (!isRemote || !isOpen) return;
    const seq = ++requestSeqRef.current;
    const searchFn = onPagedSearch;
    const timer = setTimeout(async () => {
      remoteLoadingRef.current = true;
      try {
        const page = normalizeMembersEnvelope(
          await searchFn({ q: query, limit: MEMBER_PAGE_SIZE, offset: 0 }),
        );
        if (seq !== requestSeqRef.current) return;
        setRemoteState({ items: dedupeMembersById([], page.members), search: searchFn });
        remoteMatchedRef.current = page.matched;
        remoteOffsetRef.current = MEMBER_PAGE_SIZE;
        remoteQueryRef.current = query;
      } catch {
        if (seq !== requestSeqRef.current) return;
        // Degrade to the existing empty state below, never a crash.
        setRemoteState({ items: [], search: searchFn });
        remoteMatchedRef.current = 0;
        remoteOffsetRef.current = 0;
        remoteQueryRef.current = query;
      } finally {
        if (seq === requestSeqRef.current) remoteLoadingRef.current = false;
      }
    }, MEMBER_SEARCH_DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [isRemote, isOpen, query, onPagedSearch]);

  // Next offset page, appended deduped by id. A failed later page keeps
  // the rows already loaded and stops paging instead of crashing.
  const loadNextMembersPage = async () => {
    if (!isRemote || !isOpen || remoteLoadingRef.current) return;
    if (remoteState.search !== onPagedSearch) return;
    if (remoteMatchedRef.current === null || remoteOffsetRef.current >= remoteMatchedRef.current) return;
    const q = remoteQueryRef.current ?? query;
    const offset = remoteOffsetRef.current;
    const seq = requestSeqRef.current;
    const searchFn = onPagedSearch;
    remoteLoadingRef.current = true;
    try {
      const page = normalizeMembersEnvelope(
        await searchFn({ q, limit: MEMBER_PAGE_SIZE, offset }),
      );
      if (seq !== requestSeqRef.current) return;
      setRemoteState((prev) => (prev.search === searchFn
        ? { items: dedupeMembersById(prev.items, page.members), search: searchFn }
        : prev));
      remoteMatchedRef.current = page.matched;
      remoteOffsetRef.current = offset + MEMBER_PAGE_SIZE;
    } catch {
      if (seq !== requestSeqRef.current) return;
      remoteMatchedRef.current = remoteOffsetRef.current;
    } finally {
      if (seq === requestSeqRef.current) remoteLoadingRef.current = false;
    }
  };

  const onListboxScroll = (e) => {
    const el = e.currentTarget;
    if (el.scrollTop + el.clientHeight >= el.scrollHeight - 8) {
      loadNextMembersPage();
    }
  };

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (wrapperRef.current && !wrapperRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Remote member rows arrive already filtered by the server-side q, so
  // they are shown as fetched; role rows keep the local filter verbatim.
  const filteredItems = isRemote ? remoteItems : items.filter((item) => {
    const name = type === "role" ? item.name : item.username;
    return name.toLowerCase().includes(query.toLowerCase());
  });

  const selectedItem = items.find((i) => i.id === value)
    || (isRemote ? remoteItems.find((i) => i.id === value) : undefined);

  const selectItem = (item) => {
    onChange(item.id); setIsOpen(false); setQuery(""); setActiveIndex(-1);
    // The autofocused search input unmounts on close; return focus to the
    // combobox trigger instead of dropping it on <body>.
    triggerRef.current?.focus?.();
  };
  const onSearchKeyDown = (e) => {
    if (e.key === 'Escape') { setIsOpen(false); setActiveIndex(-1); triggerRef.current?.focus?.(); return; }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      if (!filteredItems.length) return;
      setActiveIndex((i) => e.key === 'ArrowDown' ? (i + 1) % filteredItems.length : (i <= 0 ? filteredItems.length - 1 : i - 1));
    } else if (e.key === 'Enter' && activeIndex >= 0 && filteredItems[activeIndex]) {
      e.preventDefault(); selectItem(filteredItems[activeIndex]);
    }
  };

  // Keep the active descendant visible in the 200px listbox.
  const activeItemId = activeIndex >= 0 && filteredItems[activeIndex] ? filteredItems[activeIndex].id : null;
  useEffect(() => {
    if (!isOpen || !activeItemId) return;
    document.getElementById(`${listboxId}-${activeItemId}`)?.scrollIntoView?.({ block: 'nearest' });
  }, [activeItemId, isOpen, listboxId]);

  return (
    <div ref={wrapperRef} style={{ position: 'relative', width: '100%' }}>
      <div
        ref={triggerRef}
        id={id}
        role="combobox"
        aria-labelledby={labelId}
        aria-expanded={isOpen}
        aria-controls={listboxId}
        aria-haspopup="listbox"
        tabIndex={0}
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ' || e.key === 'ArrowDown') { e.preventDefault(); setIsOpen(true); } else if (e.key === 'Escape') setIsOpen(false); }}
        onClick={() => setIsOpen(!isOpen)}
        style={{
          width: '100%',
          background: '#ffffff',
          border: '1px solid var(--panel-border)',
          borderRadius: '8px',
          padding: '10px 12px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          cursor: 'pointer'
        }}
      >
        <span style={{ color: selectedItem ? 'var(--text-primary)' : 'var(--text-muted)' }}>
          {selectedItem
            ? type === "role"
              ? selectedItem.name
              : selectedItem.username
            : placeholder}
        </span>
        <ChevronDown size={18} style={{ color: 'var(--text-secondary)', transform: isOpen ? 'rotate(180deg)' : 'none', transition: 'transform 0.2s' }} />
      </div>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            style={{
              position: 'absolute',
              zIndex: 50,
              width: '100%',
              marginTop: '8px',
              background: 'var(--panel-bg)',
              border: '1px solid var(--panel-border)',
              borderRadius: '8px',
              overflow: 'hidden',
              boxShadow: '0 10px 30px rgba(0,0,0,0.5)'
            }}
          >
            <div style={{ padding: '8px', borderBottom: '1px solid var(--panel-border)', display: 'flex', alignItems: 'center' }}>
              <Search size={16} style={{ color: 'var(--text-secondary)', marginRight: '8px' }} />
              <input
                type="text"
                aria-controls={listboxId}
                aria-activedescendant={activeIndex >= 0 && filteredItems[activeIndex] ? `${listboxId}-${filteredItems[activeIndex].id}` : undefined}
                aria-autocomplete="list"
                autoFocus
                placeholder={t('pages.panelauth.search_placeholder')}
                value={query}
                onKeyDown={onSearchKeyDown}
                onChange={(e) => { setQuery(e.target.value); setActiveIndex(-1); }}
                style={{ width: '100%', background: 'transparent', border: 'none', outline: 'none', color: 'var(--text-primary)', fontSize: '0.9rem' }}
              />
            </div>
            <div role="listbox" id={listboxId} style={{ maxHeight: '200px', overflowY: 'auto' }} onScroll={isRemote ? onListboxScroll : undefined}>
              {filteredItems.length === 0 ? (
                <div style={{ padding: '12px', textAlign: 'center', color: 'var(--text-muted)', fontSize: '0.9rem' }}>{t('pages.panelauth.no_results')}</div>
              ) : (
                filteredItems.map((item, idx) => (
                  <div
                    key={item.id}
                    role="option"
                    id={`${listboxId}-${item.id}`}
                    aria-selected={idx === activeIndex}
                    onClick={() => selectItem(item)}
                    style={{ padding: '10px 12px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer', borderBottom: '1px solid rgba(17,21,8,0.02)', background: idx === activeIndex ? 'rgba(17,21,8,0.08)' : 'transparent' }}
                    onMouseEnter={(e) => e.currentTarget.style.background = 'rgba(17,21,8,0.05)'}
                    onMouseLeave={(e) => e.currentTarget.style.background = idx === activeIndex ? 'rgba(17,21,8,0.08)' : 'transparent'}
                  >
                    <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                      {type === "user" ? (
                        <UserAvatar
                          src={item.avatar ? `https://cdn.discordapp.com/avatars/${item.id}/${item.avatar}.png` : null}
                          userId={item.id}
                          size={24}
                          alt="avatar"
                        />
                      ) : (
                        <div
                          style={{
                            width: '12px',
                            height: '12px',
                            borderRadius: '50%',
                            backgroundColor: item.color
                              ? `#${item.color.toString(16).padStart(6, "0")}`
                              : "#99aab5",
                          }}
                        />
                      )}
                      <span style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>
                        {type === "role" ? item.name : item.username}
                      </span>
                    </div>
                    {value === item.id && <Check size={16} color="var(--color-cyan)" />}
                  </div>
                ))
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

const PanelAuthPage = () => {
  const { t } = useLocale();
  const { activeGuildId, guildPermission, guildPermissionLoading, guildsLoading } = useContext(GuildContext);
  const [permissions, setPermissions] = useState([]);
  const [discordRoles, setDiscordRoles] = useState([]);
  const [discordMembers, setDiscordMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [actionError, setActionError] = useState('');

  const [newTargetId, setNewTargetId] = useState("");
  const [newTargetType, setNewTargetType] = useState("role");
  const [newPermission, setNewPermission] = useState("read");

  // Paged member pages for the user picker (flow19): params present ->
  // envelope shape. Pages also enrich discordMembers (deduped by id) so
  // permission rows keep resolving names for members already searched.
  const fetchMembersPage = useCallback(async ({ q, limit, offset }) => {
    if (!activeGuildId) return { members: [], matched: 0, total: 0 };
    const res = await axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`, {
      params: { q, limit, offset },
    });
    const page = normalizeMembersEnvelope(res.data);
    setDiscordMembers((prev) => dedupeMembersById(prev, page.members));
    return page;
  }, [activeGuildId]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [authRes, rolesRes, membersRes] = await Promise.all([
        axios.get(`${API_BASE_URL}/panel_auth/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-roles/${activeGuildId}`),
        axios.get(`${API_BASE_URL}/discord-members/${activeGuildId}`, {
          params: { q: "", limit: MEMBER_PAGE_SIZE, offset: 0 },
        }),
      ]);
      setPermissions(authRes.data.permissions || []);
      setDiscordRoles(Array.isArray(rolesRes.data) ? rolesRes.data : []);
      setDiscordMembers(normalizeMembersEnvelope(membersRes.data).members);
      setError(null);
      setLoadError(null);
      setActionError('');
    } catch (err) {
      console.error(err);
      setLoadError(getRequestError(err, t('pages.panelauth.load_error')));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // Wait until the guild list and the caller's own level (exposed by
    // GET /stats/{guild} as guild_permission via GuildContext) settle,
    // so a non-owner view never flashes for the owner (or vice versa).
    if (guildsLoading || guildPermissionLoading) {
      return;
    }
    if (activeGuildId && guildPermission === "owner") {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- veri cekme effect'i; ilk yukleme setState'i bilincli
      fetchData();
    } else {
      // Non-owner managers get a read-only own-level view below. No
      // panel_auth endpoint is called here: those stay owner-only.
      setLoading(false);
      setLoadError(null);
      setError(null);
    }
  }, [activeGuildId, guildPermission, guildPermissionLoading, guildsLoading]);


  const handleAddPermission = async (e) => {
    e.preventDefault();
    if (!newTargetId) return;
    setActionError('');

    try {
      await axios.post(`${API_BASE_URL}/panel_auth/${activeGuildId}`, {
        target_id: newTargetId,
        target_type: newTargetType,
        permission_level: newPermission,
      });
      setNewTargetId("");
      fetchData();
    } catch (err) {
      console.error(err);
      setActionError(getRequestError(err, t('pages.panelauth.add_error')));
    }
  };

  const handleDelete = async (targetId) => {
    if (!window.confirm(t('pages.panelauth.delete_confirm'))) return;
    setActionError('');
    try {
      await axios.delete(
        `${API_BASE_URL}/panel_auth/${activeGuildId}/${targetId}`,
      );
      fetchData();
    } catch (err) {
      console.error(err);
      setActionError(getRequestError(err, t('pages.panelauth.delete_error')));
    }
  };

  const handlePermissionChange = async (targetId, targetType, newLevel) => {
    setActionError('');
    try {
      await axios.post(`${API_BASE_URL}/panel_auth/${activeGuildId}`, {
        target_id: targetId,
        target_type: targetType,
        permission_level: newLevel,
      });
      fetchData();
    } catch (err) {
      console.error(err);
      setActionError(getRequestError(err, t('pages.panelauth.update_error')));
    }
  };

  const getEntityName = (id, type) => {
    if (type === "role") {
      const r = discordRoles.find((r) => r.id === id);
      return r ? r.name : id;
    } else {
      const u = discordMembers.find((m) => m.id === id);
      return u ? u.username : id;
    }
  };

  // First-glance summary counts, derived only from the already-loaded
  // permission rows ({target_id, target_type, permission_level}). These
  // are rule counts, not headcounts: the payload carries no role-member
  // counts, so a role rule is counted once (see summary_role_note).
  const writeRuleCount = permissions.filter((p) => p?.permission_level === "write").length;
  const readRuleCount = permissions.filter((p) => p?.permission_level === "read").length;

  if (loading) {
    return (
      <div style={{ padding: '32px', color: 'var(--text-secondary)' }}><h1 className="visually-hidden">{t('pages.panelauth.title')}</h1>{t('common.loading')}</div>
    );
  }

  if (loadError) {
    return (
      <div style={{ padding: '32px', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="glass-panel"
          style={{ padding: '48px', textAlign: 'center', borderRadius: '16px', maxWidth: '400px' }}
        >
          <AlertTriangle size={64} style={{ color: 'var(--accent-red)', marginBottom: '24px', opacity: 0.8 }} />
          <h1 className="visually-hidden">{t('pages.panelauth.title')}</h1>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '12px' }}>{t('pages.panelauth.data_load_failed_title')}</h2>
          <p role="alert" style={{ color: 'var(--text-secondary)' }}>{loadError}</p>
        </motion.div>
      </div>
    );
  }

  if (error) {
    return (
      <div style={{ padding: '32px', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="glass-panel"
          style={{ padding: '48px', textAlign: 'center', borderRadius: '16px', maxWidth: '400px' }}
        >
          <AlertTriangle size={64} style={{ color: 'var(--accent-red)', marginBottom: '24px', opacity: 0.8 }} />
          <h1 className="visually-hidden">{t('pages.panelauth.title')}</h1>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '12px' }}>{t('pages.panelauth.access_denied_title')}</h2>
          <p role="alert" style={{ color: 'var(--text-secondary)' }}>{error}</p>
        </motion.div>
      </div>
    );
  }

  if (guildPermission !== "owner") {
    // Non-owner manager: read-only own-level view. The level comes from
    // GuildContext (GET /stats/{guild} -> guild_permission); changing
    // rules stays owner-only, so this view grants nothing.
    return (
      <div style={{ padding: '32px', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="glass-panel"
          style={{ padding: '48px', textAlign: 'center', borderRadius: '16px', maxWidth: '480px' }}
        >
          <Shield size={64} style={{ color: 'var(--accent-orange)', marginBottom: '24px', opacity: 0.8 }} />
          <h1 className="visually-hidden">{t('pages.panelauth.title')}</h1>
          <h2 style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: '12px' }}>{t('panel_auth.title')}</h2>
          <p style={{ color: 'var(--text-primary)', fontWeight: 600, marginBottom: '12px' }}>
            {t('panel_auth.your_level', { level: guildPermission })}
          </p>
          <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6 }}>{t('panel_auth.read_only_notice')}</p>
          <p style={{ color: 'var(--text-secondary)', lineHeight: 1.6, marginTop: '8px' }}>{t('panel_auth.ask_owner')}</p>
        </motion.div>
      </div>
    );
  }

  return (
    <div style={{ padding: '32px', height: '100%', overflowY: 'auto' }}>
      <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
        <div>
          <h1 style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '12px' }}>
            <Shield size={32} color="var(--accent-orange)" /> {t('pages.panelauth.title')}
          </h1>
          <p style={{ color: 'var(--text-primary)', fontWeight: 600, marginTop: '8px', lineHeight: 1.6 }}>
            {t('pages.panelauth.summary_line', { writeCount: writeRuleCount, readCount: readRuleCount, totalCount: permissions.length })}
          </p>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('pages.panelauth.summary_role_note')}</p>
          <p style={{ color: 'var(--text-secondary)', marginTop: '8px' }}>
            {t('pages.panelauth.description')}
          </p>
          <p style={{ color: 'var(--text-muted)', marginTop: '8px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('pages.panelauth.entry_gate_note')}</p>
          <p style={{ color: 'var(--text-muted)', marginTop: '8px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('pages.panelauth.highest_wins_note')}</p>
          <p style={{ color: 'var(--text-muted)', marginTop: '8px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('pages.panelauth.revoke_note')}</p>
          <p style={{ color: 'var(--text-muted)', marginTop: '8px', fontSize: '0.9rem', lineHeight: 1.6 }}>{t('pages.panelauth.discord_note')}</p>
        </div>
      </header>

      {actionError && (
        <div role="alert" style={{ padding: '12px', background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.2)', color: 'var(--accent-red)', borderRadius: '8px', fontSize: '0.9rem', marginBottom: '24px' }}>
          {actionError}
        </div>
      )}

      {/* Ekleme Kartı */}
      <motion.div
        initial={{ y: 10, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.1 }}
        className="glass-panel"
        style={{ padding: '24px', borderRadius: '16px', marginBottom: '32px', borderTop: '2px solid var(--accent-orange)' }}
      >
        <h2 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--text-primary)', display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '24px' }}>
          <Plus size={20} color="var(--accent-orange)" /> {t('pages.panelauth.new_rule_title')}
        </h2>

        <form onSubmit={handleAddPermission} style={{ display: 'flex', gap: '20px', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          <div style={{ flex: '1 1 200px' }}>
            <label htmlFor="panelauth-target-type" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.panelauth.target_type_label')}</label>
            <select
              id="panelauth-target-type"
              value={newTargetType}
              onChange={(e) => {
                setNewTargetType(e.target.value);
                setNewTargetId("");
              }}
              style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }}
            >
              <option value="role">{t('pages.panelauth.discord_role')}</option>
              <option value="user">{t('pages.panelauth.discord_user')}</option>
            </select>
          </div>

          <div style={{ flex: '2 1 300px' }}>
            <label id="panelauth-target-label" htmlFor="panelauth-target" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>
              {newTargetType === "role" ? t('pages.panelauth.select_role_label') : t('pages.panelauth.select_user_label')}
            </label>
            <SearchableSelect
              id="panelauth-target"
              type={newTargetType}
              items={newTargetType === "role" ? discordRoles : discordMembers}
              value={newTargetId}
              onChange={setNewTargetId}
              placeholder={t('pages.panelauth.select_placeholder')}
              onPagedSearch={newTargetType === "user" ? fetchMembersPage : undefined}
            />
          </div>

          <div style={{ flex: '1 1 200px' }}>
            <label htmlFor="panelauth-permission-level" style={{ display: 'block', color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: '8px' }}>{t('pages.panelauth.permission_level_label')}</label>
            <select
              id="panelauth-permission-level"
              value={newPermission}
              onChange={(e) => setNewPermission(e.target.value)}
              style={{ width: '100%', padding: '10px 12px', background: '#ffffff', border: '1px solid var(--panel-border)', color: 'var(--text-primary)', borderRadius: '8px', outline: 'none' }}
            >
              <option value="read">{t('pages.panelauth.read_only')}</option>
              <option value="write">{t('pages.panelauth.write_permission')}</option>
            </select>
          </div>

          <div style={{ flex: '0 0 auto' }}>
            <button
              type="submit"
              disabled={!newTargetId}
              style={{ 
                background: 'var(--accent-orange)', 
                color: 'var(--text-primary)', 
                border: 'none', 
                padding: '10px 24px', 
                borderRadius: '8px', 
                fontWeight: 600, 
                cursor: newTargetId ? 'pointer' : 'not-allowed',
                opacity: newTargetId ? 1 : 0.5,
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
                height: '42px'
              }}
            >
              <Plus size={18} /> {t('pages.panelauth.add_button')}
            </button>
          </div>
        </form>
      </motion.div>

      {/* Yetki Listesi */}
      <motion.div
        initial={{ y: 10, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ delay: 0.2 }}
        className="glass-panel"
        style={{ borderRadius: '16px', overflow: 'hidden' }}
      >
        <div style={{ padding: '20px 24px', borderBottom: '1px solid var(--panel-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', background: 'rgba(0,0,0,0.1)' }}>
          <h3 style={{ fontSize: '1.1rem', fontWeight: 600, color: 'var(--text-primary)', margin: 0 }}>{t('pages.panelauth.existing_permissions_title')}</h3>
          <span style={{ background: 'rgba(17,21,8,0.05)', color: 'var(--text-secondary)', fontSize: '0.8rem', padding: '4px 10px', borderRadius: '99px', border: '1px solid rgba(17,21,8,0.1)' }}>
            {t('pages.panelauth.rules_count', { count: permissions.length })}
          </span>
        </div>

        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', textAlign: 'left', borderCollapse: 'collapse' }}>
            <thead>
              <tr style={{ color: 'var(--text-muted)', fontSize: '0.8rem', textTransform: 'uppercase', letterSpacing: '0.05em', borderBottom: '1px solid var(--panel-border)' }}>
                <th style={{ padding: '16px 24px', fontWeight: 500 }}>{t('pages.panelauth.target_column')}</th>
                <th style={{ padding: '16px 24px', fontWeight: 500 }}>{t('pages.panelauth.type_column')}</th>
                <th style={{ padding: '16px 24px', fontWeight: 500 }}>{t('pages.panelauth.permission_level_label')}</th>
                <th style={{ padding: '16px 24px', fontWeight: 500, textAlign: 'right' }}>{t('pages.panelauth.action_column')}</th>
              </tr>
            </thead>
            <tbody>
              <AnimatePresence>
                {permissions.length === 0 ? (
                  <motion.tr initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                    <td colSpan="4" style={{ padding: '48px', textAlign: 'center', color: 'var(--text-muted)' }}>
                      <Shield size={48} style={{ opacity: 0.2, marginBottom: '16px' }} />
                      <p>{t('pages.panelauth.empty_rules')}</p>
                      <p style={{ fontSize: '0.85rem', marginTop: '8px' }}>{t('pages.panelauth.empty_rules_hint')}</p>
                    </td>
                  </motion.tr>
                ) : (
                  permissions.map((p) => (
                    <motion.tr
                      key={`${p.target_type}-${p.target_id}`}
                      initial={{ opacity: 0, x: -10 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, scale: 0.95 }}
                      style={{ borderBottom: '1px solid rgba(17,21,8,0.02)' }}
                    >
                      <td style={{ padding: '16px 24px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                          <div style={{ width: '36px', height: '36px', borderRadius: '10px', background: '#ffffff', border: '1px solid var(--panel-border)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                            {p.target_type === "role" ? <Users size={18} color="var(--accent-blue)" /> : <User size={18} color="var(--accent-green)" />}
                          </div>
                          <div>
                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                              <span style={{ color: 'var(--text-primary)', fontWeight: 500 }}>{getEntityName(p.target_id, p.target_type)}</span>
                              <span
                                data-tier-chip={p.permission_level === "write" ? "write" : "read"}
                                style={{
                                  padding: '2px 8px',
                                  borderRadius: '99px',
                                  fontSize: '0.75rem',
                                  fontWeight: 600,
                                  background: p.permission_level === "write" ? 'rgba(249, 115, 22, 0.12)' : 'rgba(17, 21, 8, 0.06)',
                                  color: p.permission_level === "write" ? 'var(--accent-orange)' : 'var(--text-secondary)',
                                  border: `1px solid ${p.permission_level === "write" ? 'rgba(249, 115, 22, 0.35)' : 'rgba(17, 21, 8, 0.15)'}`
                                }}
                              >
                                {p.permission_level === "write" ? t('pages.panelauth.tier_write_chip') : t('pages.panelauth.tier_read_chip')}
                              </span>
                            </div>
                            <div style={{ color: 'var(--text-muted)', fontSize: '0.75rem', fontFamily: 'monospace' }}>{p.target_id}</div>
                          </div>
                        </div>
                      </td>
                      <td style={{ padding: '16px 24px' }}>
                        <span style={{ 
                          padding: '4px 10px', 
                          borderRadius: '99px', 
                          fontSize: '0.75rem', 
                          fontWeight: 600,
                          background: p.target_type === "role" ? 'rgba(59, 130, 246, 0.1)' : 'rgba(16, 185, 129, 0.1)',
                          color: p.target_type === "role" ? 'var(--accent-blue)' : 'var(--accent-green)',
                          border: `1px solid ${p.target_type === "role" ? 'rgba(59, 130, 246, 0.2)' : 'rgba(16, 185, 129, 0.2)'}`
                        }}>
                          {p.target_type === "role" ? t('pages.panelauth.discord_role') : t('pages.panelauth.user_badge')}
                        </span>
                      </td>
                      <td style={{ padding: '16px 24px' }}>
                        <select
                          aria-label={t('pages.panelauth.permission_level_label')}
                          value={p.permission_level}
                          onChange={(e) => handlePermissionChange(p.target_id, p.target_type, e.target.value)}
                          style={{ 
                            background: 'transparent', 
                            border: 'none', 
                            color: p.permission_level === "write" ? 'var(--accent-orange)' : 'var(--text-secondary)',
                            fontWeight: p.permission_level === "write" ? 600 : 500,
                            outline: 'none',
                            cursor: 'pointer'
                          }}
                        >
                          <option value="read" style={{ background: 'var(--bg-color)', color: 'var(--text-primary)' }}>{t('pages.panelauth.read_only')}</option>
                          <option value="write" style={{ background: 'var(--bg-color)', color: 'var(--text-primary)' }}>{t('pages.panelauth.write_permission')}</option>
                        </select>
                      </td>
                      <td style={{ padding: '16px 24px', textAlign: 'right' }}>
                        <button
                          type="button"
                          className="panelauth-delete-btn"
                          onClick={() => handleDelete(p.target_id)}
                          style={{ background: 'rgba(239, 68, 68, 0.1)', border: '1px solid rgba(239, 68, 68, 0.35)', color: 'var(--accent-red)', cursor: 'pointer', padding: '8px', borderRadius: '8px', minWidth: '44px', minHeight: '44px', display: 'inline-flex', alignItems: 'center', justifyContent: 'center', opacity: 1 }}
                          title={t('pages.panelauth.remove_permission_title')}
                          aria-label={t('pages.panelauth.remove_permission_named', { name: getEntityName(p.target_id, p.target_type) })}
                        >
                          <Trash2 size={18} />
                        </button>
                      </td>
                    </motion.tr>
                  ))
                )}
              </AnimatePresence>
            </tbody>
          </table>
        </div>
      </motion.div>
    </div>
  );
};

export default PanelAuthPage;
