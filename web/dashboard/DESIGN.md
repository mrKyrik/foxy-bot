# Kumiho Panel — Design System ("Hermes Language, Light Theme")

> Single design language for the Discord server management panel.
> North star: **Ink on paper; one dominant electric lime color; nine tails, one ledger.**
>
> This file is the counterpart of the `src/index.css` variables. When changing color/typography,
> update here first, then the CSS.

Model: Hermes Agent website — sharp frames, a single flat dominant color,
condensed uppercase headlines, monospace data, and dithered (pointillist) engravings.

## Typography

| Role | Family | Usage |
| --- | --- | --- |
| Display | **Barlow Condensed** (500–700, uppercase) | Headings, brand name, large numbers |
| Body | **Manrope** (400–800) | UI text, buttons, forms |
| Data | **JetBrains Mono** | User/server IDs, log timestamps, empty-state text |

- Headings automatically get condensed + uppercase via `h1/h2/h3`; page title is `.page-title`.
- Numbers must not jitter out of alignment thanks to `font-variant-numeric: tabular-nums`.
- Small labels (`.kicker`, `.ledger-label`): 0.68–0.7rem, bold, letter-spaced, uppercase.

## Color

| Token | Value | Meaning |
| --- | --- | --- |
| `--bg-color` | `#f5f7f0` | Light paper background |
| `--bg-deep` | `#ffffff` | Sidebar |
| `--panel-bg` | `#ffffff` | Panel surface |
| `--panel-border` | `rgba(17,21,8,.12)` | Ink border line |
| `--text-primary` | `#111508` | Ink |
| `--text-secondary` | `#47503a` | Secondary text |
| `--text-muted` | `#5A6B45` | Muted text, label (AA: 5.80:1 on white, 5.37:1 on `--bg-color`) |
| `--accent` | `#3F6212` | Dark lime — text/icon accent (readable on light background) |
| `--accent-fill` | `#C8FF2E` | Electric lime — block fills only (active menu, primary button), ink text |
| `--accent-red` | `#B91C1C` | Danger — only in warning/admin sense (AA on tinted/opacity surfaces) |

Compatibility: `--color-cyan` is the old variable name; its value is the same as `--accent`.
Use `--accent` / `--accent-fill` in new code.

Background texture: very faint ink halftone dots on the body (engraving feel).
Apart from that, no gradients.

## Surfaces and components

- **Sharp corners:** `--radius-panel` and `--radius-chip` are **2px**. No glass/glow/blur.
- **Dashed-frame cards:** `.glass-panel` and `.ledger` have a 1px dashed ink border;
  row separators are dotted. The sidebar body uses a solid line.
- **Ledger statistic** (`.ledger`): a single three-cell panel; warnings appear in the first row with a clay-red
  value. No giant monument numbers.
- **Activity rows**: event icon badge + relative time (full date in the tooltip) +
  mono ID; clicking a row goes to the relevant log page.
- **Navigation**: the active item is a solid electric-lime block with ink text; the sequence number is on the right.
- **Buttons**: square corners; the primary button is a lime fill + ink text.

## Dithered Kumiho artwork

`src/components/DitherFox.jsx`: a **nine dotted-tail fan** unfolding from a single root
(no face — removed because the tails overlapped it). Usage spots:
login screen corner, log empty states (`LogPageLayout`), panel empty/loading states.
The sidebar mark is the smaller `TailMark` component (same tail language).

## Motion

- Page transitions: fade + slight rise. Cyclic animation only for the loading indicator and
  the timeline portal. Everything turns off under `prefers-reduced-motion`.

## Don'ts (AI-slop list)

- Rounded corners, glassmorphism, glow, blue/purple tech gradients.
- A colored icon box above every heading; a left-edge accent stripe; everything centered.
- Fabricated KPIs/metrics — only real numbers from the API.

## States

Every data screen must show three states: loading (fox tails + "Defter açılıyor…" quoted user-surface text),
empty (tails + a single sentence saying what will happen), filled.
