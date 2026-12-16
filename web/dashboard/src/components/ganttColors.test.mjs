import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  GANTT_GRAPHICAL_MIN_CONTRAST,
  GANTT_TRACK_HEX,
  PARTICIPANT_BAR_COLOR,
  contrastRatioHex,
  darkenHex,
  ganttBarColors,
  resolveGanttColor,
} from './ganttColors.js';

test('participant activity resolves to strong blue, never the gray token', () => {
  assert.equal(resolveGanttColor('oda_participant', 'var(--accent-purple)'), PARTICIPANT_BAR_COLOR);
  assert.equal(resolveGanttColor('oda_participant', 'var(--chart-4)'), PARTICIPANT_BAR_COLOR);
  assert.equal(resolveGanttColor('ses_participant_join', '#78716C'), PARTICIPANT_BAR_COLOR);
  assert.equal(resolveGanttColor('oda_participant', undefined), PARTICIPANT_BAR_COLOR);
  assert.notEqual(PARTICIPANT_BAR_COLOR.toLowerCase(), '#78716c');
});

test('participant bar contrasts >=3:1 against the track background', () => {
  const ratio = contrastRatioHex(PARTICIPANT_BAR_COLOR, GANTT_TRACK_HEX);
  assert.ok(
    ratio >= GANTT_GRAPHICAL_MIN_CONTRAST,
    `participant ${PARTICIPANT_BAR_COLOR} vs track ${GANTT_TRACK_HEX} = ${ratio.toFixed(2)}:1, need >=${GANTT_GRAPHICAL_MIN_CONTRAST}:1`,
  );
  // Blue-700 measured ~6.25:1 vs the composited track; keep a margin.
  assert.ok(ratio >= 5, `expected a comfortable margin, got ${ratio.toFixed(2)}:1`);
});

test('pale tokens used by log pages are lifted, strong tokens pass through', () => {
  assert.equal(resolveGanttColor('ses_stream', 'var(--accent-purple)'), PARTICIPANT_BAR_COLOR);
  assert.equal(resolveGanttColor('x', 'var(--color-purple, #78716C)'), PARTICIPANT_BAR_COLOR);
  assert.equal(resolveGanttColor('invite_create', 'var(--accent-steel)'), '#475569');
  assert.equal(resolveGanttColor('mod_kick', '#f97316'), '#C2410C');
  assert.equal(resolveGanttColor('oda_create', 'var(--color-cyan)'), 'var(--color-cyan)');
  assert.equal(resolveGanttColor('oda_delete', 'var(--accent-red)'), 'var(--accent-red)');
  assert.equal(resolveGanttColor('oda_update', 'var(--accent-blue)'), 'var(--accent-blue)');
  assert.equal(resolveGanttColor('basvuru_create', '#6366f1'), '#6366f1');
  for (const hex of ['#1D4ED8', '#475569', '#C2410C', '#6366f1']) {
    assert.ok(contrastRatioHex(hex, GANTT_TRACK_HEX) >= GANTT_GRAPHICAL_MIN_CONTRAST, hex);
  }
});

test('legend dot and bar share the exact fill; edge is darker', () => {
  for (const [kind, token] of [
    ['oda_participant', 'var(--accent-purple)'],
    ['oda_create', 'var(--color-cyan)'],
    ['oda_delete', 'var(--accent-red)'],
    ['oda_update', 'var(--accent-blue)'],
    ['invite_create', 'var(--accent-steel)'],
  ]) {
    assert.equal(resolveGanttColor(kind, token), ganttBarColors(kind, token).fill, kind);
  }
  const { fill, edge } = ganttBarColors('oda_participant', 'var(--accent-purple)');
  assert.equal(fill, PARTICIPANT_BAR_COLOR);
  assert.equal(edge, darkenHex(fill));
  assert.notEqual(edge, fill);
  assert.ok(contrastRatioHex(edge, GANTT_TRACK_HEX) > contrastRatioHex(fill, GANTT_TRACK_HEX));
  // Non-hex fills get a color-mix edge, still derived from the same fill.
  assert.match(ganttBarColors('oda_create', 'var(--color-cyan)').edge, /color-mix\(in srgb, var\(--color-cyan\) 62%/);
});

test('contrast helper matches known WCAG values', () => {
  assert.ok(Math.abs(contrastRatioHex('#000000', '#FFFFFF') - 21) < 0.01);
  assert.ok(Math.abs(contrastRatioHex('#FFFFFF', '#FFFFFF') - 1) < 0.01);
  assert.ok(Number.isNaN(contrastRatioHex('var(--accent-red)', '#FFFFFF')));
});
