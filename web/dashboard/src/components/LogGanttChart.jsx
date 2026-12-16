import { useEffect, useMemo, useRef, useState } from 'react';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import UserAvatar from './UserAvatar';
import { useLocale } from '../i18n/LocaleContext.jsx';
import { parseTimestamp } from '../utils/time';
import { ganttBarColors, resolveGanttColor } from './ganttColors.js';

/** EVENT_OPTIONS ({value,label,color}) → kind config (Bklit-shaped). */
// eslint-disable-next-line react-refresh/only-export-components -- Fast Refresh ipucu; context/sabitler bilerek ayni dosyada
export const configFromOptions = (options = []) =>
  Object.fromEntries(
    options.map((o, i) => [
      o.value,
      // Resolved locally (ganttColors.js): same string the legend dot and
      // the bar use, with pale gray tokens lifted to a visible blue/slate.
      { label: o.label, color: resolveGanttColor(o.value, o.color || `var(--chart-${(i % 5) + 1})`) },
    ])
  );

/** Point-event segment: a short pill bar anchored at the event time. */
// eslint-disable-next-line react-refresh/only-export-components -- Fast Refresh ipucu; context/sabitler bilerek ayni dosyada
export const pointSegment = (ts, kind, event, spanMs) => {
  const start = new Date(typeof ts === 'string' ? parseTimestamp(ts) : ts);
  const dur = Math.max((spanMs || 0) / 120, 60 * 1000);
  return { start, end: new Date(start.getTime() + dur), kind, progress: 1, event };
};

const ROW_H = 42;
const BAR_H = 22;
const HEADER_H = 34;
const FOOTER_H = 26;
const GROUP_H = 30;

const DAY = 86400000;
const fmtDay = new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short' });
const fmtTime = new Intl.DateTimeFormat('tr-TR', { hour: '2-digit', minute: '2-digit' });
const fmtHour = new Intl.DateTimeFormat('tr-TR', { hour: '2-digit', minute: '2-digit' });
const fmtMonth = new Intl.DateTimeFormat('tr-TR', { month: 'short' });
const fmtTickDay = new Intl.DateTimeFormat('tr-TR', { weekday: 'short', day: 'numeric' });

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/** Tick interval whose count lands roughly in [5, 14] for the span. */
function pickTickInterval(span) {
  const candidates = [60e3, 5 * 60e3, 15 * 60e3, 30 * 60e3, 36e5, 3 * 36e5, 6 * 36e5, 12 * 36e5, DAY, 2 * DAY, 7 * DAY, 14 * DAY, 30 * DAY];
  for (const iv of candidates) {
    if (span / iv <= 14) return iv;
  }
  return 30 * DAY;
}

function ticksFor(domain, interval) {
  const [d0, d1] = domain;
  const out = [];
  let t;
  if (interval < DAY) {
    const dayStart = new Date(d0); dayStart.setHours(0, 0, 0, 0);
    t = dayStart.getTime();
    while (t < d0) t += interval;
  } else {
    const dayStart = new Date(d0); dayStart.setHours(0, 0, 0, 0);
    t = dayStart.getTime();
    while (t < d0) t += interval;
  }
  for (; t <= d1; t += interval) out.push(t);
  return out;
}

const fmtTop = (t, span) => {
  if (span <= DAY) return fmtHour.format(t);
  if (span <= 2 * DAY) return fmtTickDay.format(t);
  return fmtMonth.format(t);
};
const fmtBottom = (t, span) => {
  if (span <= DAY) return fmtTime.format(t);
  if (span <= 2 * DAY) return fmtHour.format(t);
  if (span <= 14 * DAY) return fmtTickDay.format(t);
  return fmtDay.format(t);
};

// Weekend hatch toned down (was 0.07 alpha / 4px stripes): it sat behind
// every bar and fought pale fills. Bars are opaque with a darker edge now.
const hatch = {
  backgroundImage:
    'repeating-linear-gradient(45deg, rgba(17,21,8,0.025) 0 3px, transparent 3px 12px)',
};

/**
 * Log timeline in the Bklit Gantt visual language, but on a millisecond
 * domain (the panel's viewWindow / globalRange) instead of Bklit's
 * day-quantized, today-anchored viewport — voice logs need hour/minute
 * resolution and a single shared axis across channels.
 *
 * Props mirror the old adapter:
 *  rows: [{ id, name, description?, avatarUrl?, group?, onLabelClick?,
 *           dependencies?, segments: [{start,end|null,kind,progress,event}] }]
 *  links: [{ sourceRowId, sourceStart, targetRowId, targetStart }] — segment-level
 *         arrows (e.g. voice channel switches), same elbow style as Bklit.
 *  config, title, labelWidth, viewWindow, deadline, renderTooltip, bodyHeight
 *  bodyHeight: opt-in fixed max-height with its own scroll region. Default
 *  (null) renders rows at natural height so the page scroller is the only
 *  scroll container — nested gantt scrollers trap the wheel and hide rows
 *  below the fold inside cards.
 */
const LogGanttChart = ({
  rows = [],
  config,
  title,
  labelWidth = 200,
  viewWindow,
  deadline,
  links = [],
  renderTooltip,
  bodyHeight = null,
}) => {
  const { t } = useLocale();
  const resolvedTitle = title ?? t('logs.gantt.default_title');
  const wrapRef = useRef(null);
  const [wrapW, setWrapW] = useState(0);
  const [hover, setHover] = useState(null); // {rowIdx, seg, x, y}
  // Touch tap pins the tooltip (tap same segment again / tap empty plot
  // to dismiss); mouse hover keeps working as before.
  const [pinned, setPinned] = useState(null);

  useEffect(() => {
    const el = wrapRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => setWrapW(el.clientWidth));
    ro.observe(el);
    setWrapW(el.clientWidth);
    return () => ro.disconnect();
  }, []);

  // On narrow screens the fixed 200px label column would leave almost no
  // room for the plot; shrink it proportionally (min 108px) below 640px.
  const effLabelWidth =
    wrapW > 0 && wrapW < 640
      ? Math.min(labelWidth, Math.max(108, Math.round(wrapW * 0.36)))
      : labelWidth;
  const plotW = Math.max(0, wrapW - effLabelWidth);

  const prepared = useMemo(() => {
    const [winMin, winMax] = viewWindow || [null, null];
    let domMin = winMin, domMax = winMax;
    const out = rows
      .map((row) => {
        const segments = (row.segments || [])
          .map((s) => {
            const start = s.start instanceof Date ? s.start.getTime() : new Date(s.start).getTime();
            const rawEnd = s.end ? (s.end instanceof Date ? s.end.getTime() : new Date(s.end).getTime()) : null;
            if (winMin != null && rawEnd != null && rawEnd < winMin) return null;
            if (winMax != null && start > winMax) return null;
            return {
              ...s,
              __origStart: start,
              start: winMin != null && start < winMin ? winMin : start,
              end: rawEnd == null ? null : winMax != null && rawEnd > winMax ? winMax : rawEnd,
            };
          })
          .filter(Boolean)
          .sort((a, b) => a.start - b.start);
        return { ...row, segments };
      })
      .filter((r) => r.segments.length > 0);

    if (domMin == null || domMax == null) {
      let mn = Infinity, mx = -Infinity;
      out.forEach((r) => r.segments.forEach((s) => {
        mn = Math.min(mn, s.start);
        mx = Math.max(mx, s.end ?? Date.now());
      }));
      if (!Number.isFinite(mn)) return { rows: out, domain: null };
      const pad = Math.max((mx - mn) * 0.04, 5 * 60e3);
      if (domMin == null) domMin = mn - pad;
      if (domMax == null) domMax = mx + pad;
    }
    // Cap open-ended segments at the domain end (now / window end).
    out.forEach((r) => r.segments.forEach((s) => { if (s.end == null) s.end = domMax; }));
    return { rows: out, domain: [domMin, domMax] };
  }, [rows, viewWindow]);

  const { rows: data, domain } = prepared;

  // Flat render list with group headers.
  const flat = useMemo(() => {
    const list = [];
    let lastGroup = null;
    data.forEach((row) => {
      if (row.group && row.group !== lastGroup) {
        list.push({ type: 'group', name: row.group, key: `g:${row.group}` });
        lastGroup = row.group;
      } else if (!row.group) {
        lastGroup = null;
      }
      list.push({ type: 'row', row, key: row.id });
    });
    return list;
  }, [data]);

  const totalBodyH = flat.reduce((h, it) => h + (it.type === 'group' ? GROUP_H : ROW_H), 0);

  const ticks = useMemo(() => {
    if (!domain) return { top: [], fine: [], span: 0 };
    const span = domain[1] - domain[0];
    const fineIv = pickTickInterval(span);
    const topIv = fineIv * (span > 14 * DAY ? 2 : 4);
    return { fine: ticksFor(domain, fineIv), top: ticksFor(domain, topIv), fineIv, topIv, span };
  }, [domain]);

  const weekends = useMemo(() => {
    if (!domain) return [];
    const out = [];
    const d = new Date(domain[0]); d.setHours(0, 0, 0, 0);
    for (let t = d.getTime(); t <= domain[1]; t += DAY) {
      const day = new Date(t).getDay();
      if (day === 0 || day === 6) out.push(t);
    }
    return out;
  }, [domain]);

  const resolvedLinks = useMemo(() => {
    if (!domain || plotW === 0) return [];
    const [d0, d1] = domain;
    const rowY = new Map();
    let y = 0;
    flat.forEach((it) => {
      rowY.set(it.key, y);
      y += it.type === 'group' ? GROUP_H : ROW_H;
    });
    const pct = (t) => ((t - d0) / (d1 - d0)) * plotW;
    const findSeg = (rowId, startMs) => {
      const row = data.find((r) => r.id === rowId);
      if (!row) return null;
      return row.segments.find((s) => s.__origStart === startMs || s.start === startMs) || null;
    };
    return links
      .map((l) => {
        const sRow = data.find((r) => r.id === l.sourceRowId);
        const tRow = data.find((r) => r.id === l.targetRowId);
        const sSeg = findSeg(l.sourceRowId, l.sourceStart);
        const tSeg = findSeg(l.targetRowId, l.targetStart);
        if (!sRow || !tRow || !sSeg || !tSeg) return null;
        const x1 = effLabelWidth + pct(sSeg.end);
        const x2 = effLabelWidth + pct(tSeg.start);
        const y1 = (rowY.get(sRow.id) ?? 0) + ROW_H / 2;
        const y2 = (rowY.get(tRow.id) ?? 0) + ROW_H / 2;
        const stub = 10;
        const sx = Math.min(x1 + stub, x1 + Math.abs(x2 - x1) / 2) ;
        const path = y1 === y2
          ? `M ${x1} ${y1} L ${x2 - 6} ${y2}`
          : `M ${x1} ${y1} L ${sx} ${y1} L ${sx} ${y2} L ${x2 - 6} ${y2}`;
        return { path, key: `${l.sourceRowId}:${l.sourceStart}->${l.targetRowId}:${l.targetStart}`, x2, y2 };
      })
      .filter(Boolean);
  }, [links, data, flat, domain, plotW, effLabelWidth]);

  if (!domain || data.length === 0) return null;
  const [d0, d1] = domain;
  const span = d1 - d0;
  const pctOf = (t) => `${(((t - d0) / span) * 100).toFixed(4)}%`;
  // eslint-disable-next-line react-hooks/purity -- render'da 'bugun' isareti icin anlik saat gerekli
  const now = Date.now();
  const showToday = now >= d0 && now <= d1;
  const freezeMs = deadline ? (deadline instanceof Date ? deadline.getTime() : new Date(deadline).getTime()) : null;

  const segStyle = (s, isActive = false) => {
    const look = config?.[s.kind];
    const { fill, edge } = ganttBarColors(s.kind, look?.color || look?.gradient?.from || 'var(--chart-1)');
    const grad = look?.gradient
      ? `linear-gradient(90deg, ${resolveGanttColor(s.kind, look.gradient.from)}, ${resolveGanttColor(s.kind, look.gradient.to)})`
      : fill;
    const left = pctOf(s.start);
    const width = `calc(${pctOf(s.end)} - ${left})`;
    return {
      left,
      width,
      background: grad,
      border: `${isActive ? 2 : 1.5}px solid ${edge}`,
      boxShadow: isActive
        ? `0 0 0 2px ${edge}, 0 3px 10px rgba(17,21,8,0.35)`
        : `0 1px 3px rgba(17,21,8,0.22), inset 0 0 0 1px ${edge}`,
      filter: isActive ? 'brightness(1.08) saturate(1.1)' : undefined,
    };
  };

  const computeHover = (clientX, clientY) => {
    const wrap = wrapRef.current;
    if (!wrap) return null;
    const wr = wrap.getBoundingClientRect();
    const x = clientX - wr.left;
    const y = clientY - wr.top - HEADER_H;
    const plotX = x - effLabelWidth;
    if (plotX < 0 || plotX > plotW) return null;
    const t = d0 + (plotX / Math.max(plotW, 1)) * span;
    // Find row by stored y within the scroll body.
    const bodyEl = wrap.querySelector('[data-gantt-body]');
    const scrollTop = bodyEl ? bodyEl.scrollTop : 0;
    const yy = y + scrollTop;
    let acc = 0, found = null;
    flat.forEach((it) => {
      const h = it.type === 'group' ? GROUP_H : ROW_H;
      if (it.type === 'row' && yy >= acc && yy < acc + h) { found = it.row; }
      acc += h;
    });
    if (!found) return null;
    const seg =
      found.segments.find((s) => t >= s.start && t <= s.end) ||
      found.segments.reduce((best, s) =>
        Math.abs(s.start - t) < Math.abs((best?.start ?? Infinity) - t) ? s : best, null);
    return { row: found, seg, x, y: clientY - wr.top, t };
  };

  const onPointerMove = (e) => {
    // Touch drags scroll the page; they must not drive hover tooltips.
    if (e.pointerType === 'touch') return;
    setHover(computeHover(e.clientX, e.clientY));
  };

  const onPointerDown = (e) => {
    if (e.pointerType !== 'touch') return;
    const hit = computeHover(e.clientX, e.clientY);
    if (!hit || !hit.seg) { setPinned(null); return; }
    const same = pinned && pinned.row?.id === hit.row.id
      && pinned.seg?.start?.getTime?.() === hit.seg.start?.getTime?.();
    setPinned(same ? null : hit);
  };

  const tip = hover?.seg ? hover : pinned;

  const tooltipStyle = (active) => {
    if (!active) return null;
    const wrapWNow = wrapRef.current?.clientWidth || 0;
    const w = Math.min(280, Math.max(200, wrapWNow - 16));
    const left = clamp(active.x + 14, 8, Math.max(8, wrapWNow - w - 8));
    const top = clamp(active.y - 20, HEADER_H + 4, Math.max(HEADER_H + 4, (wrapRef.current?.clientHeight || 0) - 190));
    return { left, top };
  };

  const renderTickRow = (list, fmt) => (
    <div style={{ position: 'relative', flex: 1, height: '100%' }}>
      {list.map((t) => (
        <span
          key={t}
          style={{
            position: 'absolute', left: pctOf(t), top: '50%', transform: 'translate(-50%, -50%)',
            fontSize: 11, color: 'var(--chart-label)', whiteSpace: 'nowrap',
          }}
        >
          {fmt(t)}
        </span>
      ))}
    </div>
  );

  const plotLayers = () => (
    <>
      {weekends.map((t) => (
        <div key={`w${t}`} style={{ ...hatch, position: 'absolute', top: 0, bottom: 0, left: pctOf(t), width: pctOf(t + DAY) === '0%' ? 0 : `calc(${pctOf(t + DAY)} - ${pctOf(t)})` }} />
      ))}
      {ticks.fine.map((t) => (
        <div key={`g${t}`} style={{ position: 'absolute', top: 0, bottom: 0, left: pctOf(t), width: 1, background: 'var(--chart-grid)', borderLeft: '1px dashed rgba(17,21,8,0.10)' }} />
      ))}
      {showToday && (
        <div style={{ position: 'absolute', top: 0, bottom: 0, left: pctOf(now), width: 1, background: 'var(--chart-foreground)', opacity: 0.65 }} />
      )}
      {freezeMs != null && freezeMs >= d0 && freezeMs <= d1 && (
        <div style={{ position: 'absolute', top: 0, bottom: 0, left: pctOf(freezeMs), right: 0, ...hatch, backgroundImage: 'repeating-linear-gradient(45deg, rgba(220,38,38,0.18) 0 5px, transparent 5px 10px)', borderLeft: '1px solid var(--accent-red)' }} />
      )}
    </>
  );

  return (
    <div
      ref={wrapRef}
      onPointerMove={onPointerMove}
      onPointerDown={onPointerDown}
      onPointerLeave={() => setHover(null)}
      style={{ position: 'relative', minWidth: 0, maxWidth: '100%', border: '1px solid var(--panel-border)', borderRadius: 2, background: 'var(--panel-bg)', fontFamily: 'var(--font-body)' }}
    >
      {/* Top axis */}
      <div style={{ display: 'flex', height: HEADER_H, borderBottom: '1px solid var(--panel-border)' }}>
        <div style={{ width: effLabelWidth, minWidth: effLabelWidth, flexShrink: 0, padding: '0 20px', display: 'flex', alignItems: 'center', fontSize: 12, color: 'var(--chart-label)', borderRight: '1px solid var(--panel-border)' }}>
          {resolvedTitle}
        </div>
        {renderTickRow(ticks.top, (t) => fmtTop(t, span))}
        {showToday && (
          <span style={{ position: 'absolute', left: effLabelWidth + (plotW * (now - d0)) / span, top: 6, transform: 'translateX(-50%)', background: 'var(--chart-foreground)', color: '#fff', fontSize: 11, fontWeight: 600, padding: '2px 10px', borderRadius: 999, whiteSpace: 'nowrap', zIndex: 30 }}>
            › Today · {fmtDay.format(now)}
          </span>
        )}
      </div>

      {/* Body */}
      <div data-gantt-body style={bodyHeight ? { maxHeight: bodyHeight, overflowY: 'auto', overflowX: 'hidden', scrollbarGutter: 'stable', position: 'relative' } : { position: 'relative' }}>
        <div style={{ position: 'relative', height: totalBodyH }}>
          {flat.map((it) => {
            if (it.type === 'group') {
              return (
                <div key={it.key} style={{ height: GROUP_H, display: 'flex', alignItems: 'center', padding: '0 12px', gap: 8, background: 'var(--panel-bg-hover)', borderBottom: '1px solid var(--panel-border)', fontSize: 12.5, fontWeight: 700, color: 'var(--text-secondary)', position: 'relative', zIndex: 6 }}>
                  <span style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--color-cyan)', boxShadow: '0 0 6px var(--color-cyan)' }} />
                  {it.name}
                </div>
              );
            }
            const row = it.row;
            const first = row.segments[0];
            const last = row.segments[row.segments.length - 1];
            const isHoverRow = hover?.row?.id === row.id || pinned?.row?.id === row.id;
            return (
              <div key={row.id} style={{ display: 'flex', height: ROW_H, borderBottom: '1px solid rgba(17,21,8,0.05)', background: isHoverRow ? 'rgba(77,124,15,0.05)' : 'transparent' }}>
                <div
                  onClick={row.onLabelClick}
                  title={row.onLabelClick ? t('logs.gantt.click_for_details', { name: row.name }) : undefined}
                  style={{
                    width: effLabelWidth, minWidth: effLabelWidth, flexShrink: 0, padding: '0 12px 0 8px', display: 'flex', alignItems: 'center', gap: 8,
                    borderRight: '1px solid var(--panel-border)', cursor: row.onLabelClick ? 'pointer' : 'default',
                    position: 'relative', zIndex: 7, background: 'var(--panel-bg)',
                  }}
                >
                  {row.avatarUrl && <UserAvatar src={row.avatarUrl} userId={row.id} size={28} alt="" style={{ flexShrink: 0 }} />}
                  <span style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', minWidth: 0 }}>
                    <span style={{ fontSize: 13, fontWeight: 600, color: 'var(--text-primary)', lineHeight: 1.15, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{row.name}</span>
                    {row.description && <span style={{ fontSize: 12, color: 'var(--text-muted)', lineHeight: 1.2, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{row.description}</span>}
                  </span>
                </div>
                <div style={{ position: 'relative', flex: 1 }}>
                  {plotLayers(row)}
                  {/* track */}
                  {first && last && (
                    <div style={{ position: 'absolute', top: '50%', transform: 'translateY(-50%)', height: BAR_H + 8, left: pctOf(first.start), width: `calc(${pctOf(last.end)} - ${pctOf(first.start)})`, background: 'rgba(17,21,8,0.035)', border: '1px solid rgba(17,21,8,0.10)', borderRadius: (BAR_H + 8) / 2 }} />
                  )}
                  {row.segments.map((s, i) => {
                    const isActiveSeg = (cand) =>
                      !!cand?.row && !!cand?.seg && cand.row.id === row.id &&
                      cand.seg.start === s.start && cand.seg.kind === s.kind;
                    const isActive = isActiveSeg(hover) || isActiveSeg(pinned);
                    const st = segStyle(s, isActive);
                    const prog = s.progress;
                    const thin = /camera|stream|cam$/.test(s.kind || '');
                    const hBase = thin ? 10 : BAR_H;
                    const h = isActive ? hBase + 4 : hBase;
                    return (
                      <div key={i} style={{ position: 'absolute', top: '50%', transform: 'translateY(-50%)', height: h, minHeight: thin ? 10 : BAR_H, minWidth: thin ? 4 : 6, borderRadius: h / 2, overflow: 'hidden', zIndex: isActive ? 5 : undefined, ...st }}>
                        {prog != null && prog < 1 && (
                          <div style={{ position: 'absolute', inset: 0, right: `${(1 - prog) * 100}%`, background: 'rgba(255,255,255,0.22)' }} />
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}

          {/* Dependency arrows (segment-level) */}
          {resolvedLinks.length > 0 && (
            <svg width="100%" height={totalBodyH} style={{ position: 'absolute', top: 0, left: 0, pointerEvents: 'none', zIndex: 8, overflow: 'visible' }}>
              <defs>
                <marker id="gantt-arrow" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
                  <path d="M0,0 L6,3 L0,6 Z" fill="var(--chart-link-active)" />
                </marker>
              </defs>
              {resolvedLinks.map((l) => (
                <path key={l.key} d={l.path} fill="none" stroke="var(--chart-link)" strokeWidth="1.5" strokeDasharray="4 4" strokeLinejoin="round" markerEnd="url(#gantt-arrow)" opacity="0.85" />
              ))}
            </svg>
          )}
        </div>
      </div>

      {/* Bottom axis */}
      <div style={{ display: 'flex', height: FOOTER_H, borderTop: '1px solid var(--panel-border)' }}>
        <div style={{ width: effLabelWidth, minWidth: effLabelWidth, flexShrink: 0, borderRight: '1px solid var(--panel-border)' }} />
        {renderTickRow(ticks.fine, (t) => fmtBottom(t, span))}
      </div>

      {/* Tooltip */}
      {tip && tip.seg && renderTooltip && (
        // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
        <div style={{ position: 'absolute', zIndex: 50, pointerEvents: 'none', ...tooltipStyle(tip) }}>
          <div style={{ background: 'var(--chart-tooltip-background)', border: '1px solid var(--panel-border)', borderRadius: 12, boxShadow: '0 12px 32px rgba(17,21,8,0.18)', overflow: 'hidden' }}>
            {renderTooltip({ event: tip.seg.event, row: tip.row, segment: { ...tip.seg, start: new Date(tip.seg.start), end: tip.seg.end != null ? new Date(tip.seg.end) : null }, date: new Date(tip.t) })}
          </div>
        </div>
      )}
      {tip && tip.seg && !renderTooltip && (
        // eslint-disable-next-line react-hooks/refs -- latest-ref deseni bilincli (yorumlara bakin)
        <div style={{ position: 'absolute', zIndex: 50, pointerEvents: 'none', ...tooltipStyle(tip) }}>
          <div style={{ background: 'var(--chart-tooltip-background)', border: '1px solid var(--panel-border)', borderRadius: 12, boxShadow: '0 12px 32px rgba(17,21,8,0.18)', overflow: 'hidden', minWidth: 200 }}>
            <TooltipHeader>{tip.seg.event?.username || tip.row.name}</TooltipHeader>
            <div style={{ padding: '10px 14px', fontSize: 13, color: 'var(--text-secondary)' }}>
              {fmtDay.format(tip.seg.start)} — {tip.seg.end != null ? fmtDay.format(tip.seg.end) : t('logs.gantt.ongoing')}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default LogGanttChart;
