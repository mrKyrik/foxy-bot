import React, { useEffect, useMemo, useState } from 'react';
import {
  GanttChart,
  GanttLabels,
  GanttLabel,
  GanttLabelDescription,
  GanttAxis,
  GanttToday,
  GanttWeekends,
  GanttGrid,
  GanttDeadline,
  GanttDependencies,
  GanttBars,
  GanttTooltip,
} from '@/components/charts/gantt';
import { TooltipHeader } from '@/components/charts/tooltip/tooltip-content';
import { parseTimestamp } from '../utils/time';

/** EVENT_OPTIONS ({value,label,color}) → Bklit GanttConfig. */
export const configFromOptions = (options = []) =>
  Object.fromEntries(
    options.map((o, i) => [
      o.value,
      { label: o.label, color: o.color || `var(--chart-${(i % 5) + 1})` },
    ])
  );

/** Point-event segment: a short pill bar anchored at the event time. */
export const pointSegment = (ts, kind, event, spanMs) => {
  const start = new Date(typeof ts === 'string' ? parseTimestamp(ts) : ts);
  const dur = Math.max((spanMs || 0) / 120, 60 * 60 * 1000);
  return { start, end: new Date(start.getTime() + dur), kind, progress: 1, event };
};

const fmtDay = new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short' });

/**
 * Shared log timeline built on the Bklit Gantt Chart (studio config:
 * rowHeight 42, barHeight 22, reveal past on, layers in prompt order,
 * Legend hidden). Segments are clipped to the global viewWindow so the
 * minimap zoom still drives every page.
 *
 * rows: [{ id, name, description, dependencies?, segments: [{start,end,kind,progress,event}] }]
 */
const LogGanttChart = ({
  rows = [],
  config,
  title = 'Etkinlik',
  labelWidth = 200,
  viewWindow,
  deadline,
  renderTooltip,
  bodyHeight = 440,
}) => {
  const [addedDeps, setAddedDeps] = useState([]);
  const [removedDeps, setRemovedDeps] = useState([]);

  const baseSignature = useMemo(
    () =>
      rows
        .map((r) => `${r.id}:${(r.dependencies || []).map((d) => (typeof d === 'string' ? d : d.id)).join(',')}`)
        .join('|'),
    [rows]
  );
  useEffect(() => {
    setAddedDeps([]);
    setRemovedDeps([]);
  }, [baseSignature]);

  const data = useMemo(() => {
    const [winMin, winMax] = viewWindow || [null, null];
    const removed = new Set(removedDeps.map((d) => `${d.target}->${d.source}`));
    return rows
      .map((row) => {
        const segments = (row.segments || [])
          .map((s) => {
            const start = s.start instanceof Date ? s.start : new Date(s.start);
            const end = s.end ? (s.end instanceof Date ? s.end : new Date(s.end)) : null;
            if (winMin != null && end && end.getTime() < winMin) return null;
            if (winMax != null && start.getTime() > winMax) return null;
            return {
              ...s,
              start: winMin != null && start.getTime() < winMin ? new Date(winMin) : start,
              end: end && winMax != null && end.getTime() > winMax ? new Date(winMax) : end,
            };
          })
          .filter(Boolean)
          .sort((a, b) => a.start - b.start);

        const deps = (row.dependencies || []).filter((d) => {
          const id = typeof d === 'string' ? d : d.id;
          return !removed.has(`${row.id}->${id}`);
        });
        addedDeps
          .filter((d) => d.target === row.id)
          .forEach((d) => deps.push({ id: d.source, type: d.type || 'FS' }));

        return { ...row, segments, dependencies: deps, __segments: segments };
      })
      .filter((r) => r.segments.length > 0);
  }, [rows, viewWindow, addedDeps, removedDeps]);

  const freeze = useMemo(() => {
    if (deadline) return deadline instanceof Date ? deadline : new Date(deadline);
    let max = null;
    data.forEach((r) =>
      r.segments.forEach((s) => {
        if (s.end && (!max || s.end > max)) max = s.end;
      })
    );
    return max;
  }, [data, deadline]);

  const addDependency = (conn) =>
    setAddedDeps((prev) =>
      prev.some((d) => d.source === conn.source && d.target === conn.target)
        ? prev
        : [...prev, conn]
    );
  const removeDependency = (conn) =>
    setRemovedDeps((prev) => [...prev, conn]);

  if (data.length === 0) return null;

  return (
    <GanttChart
      data={data}
      config={config}
      defaultRevealed
      rowHeight={42}
      barHeight={22}
      bodyHeight={bodyHeight}
    >
      <GanttLabels title={title} width={labelWidth}>
        {(row) => (
          <span
            onClick={row.datum.onLabelClick}
            style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', cursor: row.datum.onLabelClick ? 'pointer' : undefined }}
            title={row.datum.onLabelClick ? `${row.name} (Detaylar için tıkla)` : undefined}
          >
            <GanttLabel>{row.name}</GanttLabel>
            {row.datum.description ? (
              <GanttLabelDescription>{row.datum.description}</GanttLabelDescription>
            ) : null}
          </span>
        )}
      </GanttLabels>
      <GanttAxis position="top" />
      <GanttToday />
      <GanttWeekends />
      <GanttGrid fadeVertical strokeDasharray="3 3" />
      {freeze ? <GanttDeadline date={freeze} label="Due" /> : null}
      <GanttDependencies
        strokeDasharray="4 4"
        onConnect={addDependency}
        onDisconnect={removeDependency}
      />
      <GanttBars radius={11} startLabel={false} />
      <GanttAxis position="bottom" />
      <GanttTooltip
        content={(ctx) => {
          const seg =
            (ctx.row.datum.__segments || []).find(
              (s) => ctx.segment && s.start.getTime() === ctx.segment.start.getTime() && s.kind === ctx.segment.kind
            ) || ctx.segment;
          const event = seg?.event;
          if (renderTooltip) return renderTooltip({ event, row: ctx.row, segment: seg, date: ctx.date });
          const look = ctx.segment?.kind && config?.[ctx.segment.kind];
          const first = ctx.row.segments[0];
          const last = ctx.row.segments.at(-1);
          const color = look?.color || look?.gradient?.from || 'var(--chart-1)';
          return (
            <div className="min-w-[200px]">
              <TooltipHeader>{event?.username || ctx.row.name}</TooltipHeader>
              <div className="space-y-2 px-3.5 py-3 text-sm">
                <div className="flex items-center justify-between gap-6">
                  <div className="flex items-center gap-2">
                    <span className="size-2 shrink-0 rounded-full" style={{ backgroundColor: color }} />
                    <span className="font-medium text-chart-tooltip-foreground">
                      {look?.label || ctx.segment?.kind || '—'}
                    </span>
                  </div>
                  <span className="text-chart-tooltip-muted tabular-nums">{fmtDay.format(ctx.date)}</span>
                </div>
                {first ? (
                  <div className="flex items-center justify-between gap-6">
                    <span className="pl-4 text-chart-tooltip-muted">Start</span>
                    <span className="font-medium text-chart-tooltip-foreground tabular-nums">
                      {fmtDay.format(first.start)}
                    </span>
                  </div>
                ) : null}
                <div className="flex items-center justify-between gap-6">
                  <span className="pl-4 text-chart-tooltip-muted">Progress</span>
                  <span className="font-medium text-chart-tooltip-foreground tabular-nums">
                    {Math.round((seg?.progress ?? ctx.row.progress ?? 1) * 100)}%
                  </span>
                </div>
                {last?.end ? (
                  <div className="flex items-center justify-between gap-6">
                    <span className="pl-4 text-chart-tooltip-muted">End</span>
                    <span className="font-medium text-chart-tooltip-foreground tabular-nums">
                      {fmtDay.format(last.end)}
                    </span>
                  </div>
                ) : null}
              </div>
            </div>
          );
        }}
      />
    </GanttChart>
  );
};

export default LogGanttChart;
