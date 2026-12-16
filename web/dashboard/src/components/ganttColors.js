/**
 * Local Gantt bar colours (flow13-ganttvis).
 *
 * Deliberately NOT global theme tokens: the parallel contrast-token task
 * owns `--accent-purple` / `--chart-*` in index.css. Bars and the legend
 * chips both resolve through here, so a legend dot and its bar always
 * carry the identical fill string.
 *
 * Problem tokens in the log pages are pale on the near-white track:
 *   --accent-purple / --chart-4 / #78716C  stone gray   (~4.5:1, reads pale)
 *   --accent-steel / #7d8a68               sage gray    (~3.4:1)
 *   #f97316                                orange-500   (~2.6:1)
 * Participant activity (kind contains "participant") is forced to a
 * strong blue regardless of the configured token, so it can never fall
 * back to gray-on-gray.
 */

export const PARTICIPANT_BAR_COLOR = '#1D4ED8'; // blue-700
export const STEEL_BAR_COLOR = '#475569'; // slate-600
export const ORANGE_BAR_COLOR = '#C2410C'; // orange-700 (existing palette hue, darker)

/** Track fill: rgba(17,21,8,0.035) composited over the white panel. */
export const GANTT_TRACK_HEX = '#F7F7F6';

export const GANTT_GRAPHICAL_MIN_CONTRAST = 3;

const TOKEN_OVERRIDES = new Map([
  ['var(--accent-purple)', PARTICIPANT_BAR_COLOR],
  ['var(--color-purple)', PARTICIPANT_BAR_COLOR],
  ['var(--chart-4)', PARTICIPANT_BAR_COLOR],
  ['#78716c', PARTICIPANT_BAR_COLOR],
  ['var(--accent-steel)', STEEL_BAR_COLOR],
  ['#7d8a68', STEEL_BAR_COLOR],
  ['#f97316', ORANGE_BAR_COLOR],
]);

const normalize = (c) => String(c ?? '').trim().toLowerCase().replace(/\s+/g, '');

export function parseHexColor(value) {
  const m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(String(value ?? '').trim());
  if (!m) return null;
  let hex = m[1];
  if (hex.length === 3) hex = hex.split('').map((ch) => ch + ch).join('');
  return [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

export function relativeLuminanceHex(value) {
  const rgb = parseHexColor(value);
  if (!rgb) return null;
  const lin = rgb.map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
}

/** WCAG contrast ratio between two hex colours; NaN if either is not hex. */
export function contrastRatioHex(a, b) {
  const la = relativeLuminanceHex(a);
  const lb = relativeLuminanceHex(b);
  if (la == null || lb == null) return NaN;
  const [hi, lo] = la >= lb ? [la, lb] : [lb, la];
  return (hi + 0.05) / (lo + 0.05);
}

/** Darken a hex colour toward black by `keep` (0..1 fraction retained). */
export function darkenHex(value, keep = 0.68) {
  const rgb = parseHexColor(value);
  if (!rgb) return value;
  const out = rgb.map((v) => Math.round(v * keep));
  return `#${out.map((v) => v.toString(16).padStart(2, '0')).join('')}`.toUpperCase();
}

/**
 * Resolve the exact fill string for a bar / legend dot.
 * Participant kinds always win over the configured token.
 */
export function resolveGanttColor(kind, configuredColor) {
  if (kind && /participant/i.test(String(kind))) return PARTICIPANT_BAR_COLOR;
  const raw = configuredColor ?? '';
  if (!String(raw).trim()) return 'var(--chart-1)';
  const norm = normalize(raw);
  // var(--color-purple, #78716C) and friends: prefix match covers fallbacks.
  if (norm.startsWith('var(--accent-purple') || norm.startsWith('var(--color-purple')) {
    return PARTICIPANT_BAR_COLOR;
  }
  return TOKEN_OVERRIDES.get(norm) ?? raw;
}

/** Fill + darker edge for a bar; legend dots use `fill` (identical string). */
export function ganttBarColors(kind, configuredColor) {
  const fill = resolveGanttColor(kind, configuredColor);
  const edge = parseHexColor(fill)
    ? darkenHex(fill, 0.68)
    : `color-mix(in srgb, ${fill} 62%, #111508)`;
  return { fill, edge };
}
