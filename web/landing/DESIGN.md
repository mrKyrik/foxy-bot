---
version: alpha
name: Kumiho
description: Hermes language adaptation — sharp corners, electric lime, soft paper/navy backgrounds, editorial typography.
colors:
  primary: "#edff45"
  on-primary: "#0b0b24"
  lime-ink: "#556200"
  paper: "#f2f2f2"
  paper-soft: "#fdfdfd"
  navy: "#07071a"
  navy-panel: "#0d0d1e"
  navy-raised: "#141428"
  ink: "#0b0b24"
typography:
  display:
    fontFamily: Oswald
    fontSize: 3.4rem
    fontWeight: 400
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  serif-accent:
    fontFamily: EB Garamond
    fontSize: 3.4rem
    fontStyle: italic
    fontWeight: 500
  body:
    fontFamily: Mona Sans
    fontSize: 1rem
    fontWeight: 400
    lineHeight: 1.6
  signal:
    fontFamily: JetBrains Mono
    fontSize: 0.72rem
    fontWeight: 700
    letterSpacing: "0.14em"
rounded:
  chip: 2px
  control: 3px
  card: 4px
  tile: 6px
  panel: 0px
spacing:
  tight: 8px
  base: 16px
  section: 112px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.control}"
    padding: 11px 22px
  button-primary-hover:
    backgroundColor: "#d9ec2e"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.control}"
  button-on-lime:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.paper}"
    rounded: "{rounded.control}"
    padding: 16px 29px
---

## Overview

Kumiho looks like an engraving ledger, not a SaaS template: soft paper
(`#f2f2f2` / `#fdfdfd`) and deep navy (`#07071a`) panels are divided by 1px hairlines;
panels have no corners and are not overlapped. The single accent is electric
lime, which speaks only in the primary action and the active state. North star:
"Every section says one idea; numbers, icons, and boxes are not decoration."

This language was derived from Hermes Agent (sources below), not copied one-to-one:
Kumiho's lime replaced Hermes's blue brand, and the bot's own square logo frame and hairline cell grid replaced the engraving sun/hands
motif.

## Sources (analyzed Hermes code)

- Marketing site `hermesagent.com` — source code is not in the closed repo; the live
  page was measured: brand blue `#0000f2`, paper `#f2f2f2`, dark `#19192f`,
  fonts Oswald + Mona Sans (`hermes-portal-v2` areas in the live CSS chunks, 3px control radius). Composition: numbered features
  (`#1 Connect`, `#2 Remember`…); instead of a centered editorial hero, Kumiho
  uses a left-aligned heading.
- Open source `NousResearch/hermes-agent`:
  - `apps/desktop/src/app/redesign/tokens/shape.css` — radius vocabulary
    (chip 2, control 3, card 4, surface 6, tile 12; "radius says what it is").
    The Kumiho marketing page is deliberately sharper: it never goes above 6px, panel 0px.
  - `apps/desktop/src/app/redesign/tokens/type.css` — Oswald display,
    Mona Sans body, JetBrains Mono for raw data/signal only; display
    tracking `-1px` class, captions with open tracking.
  - `apps/desktop/src/app/redesign/tokens/color.css` — ink ladder
    (text never goes below %60 ink), hairlines always 1px.
  - `apps/desktop/src/app/redesign/tokens/motion.css` — 120/180/240ms,
    single easing `cubic-bezier(0.2, 0.8, 0.2, 1)`, hover enters instantly.
  - `apps/docs/src/styles/global.css` — documentation site dark navy
    (`#07070d`) + gold primary; the Kumiho promotion took its dark hero/navy panels
    from here, and its lime identity from the marketing site.
- Composition of the marketing page: numbered features (`#1 Connect`,
  `#2 Remember`…); instead of a centered editorial hero, Kumiho uses a left-aligned
  heading + square-framed logo; sections are separated by hairlines.

## Colors

- **Primary / electric lime (`#edff45`):** The single signature color. Text on it is
  navy (`#0b0b24`). Only in the primary button, active nav line, mono label
  square, terminal prefix, and CTA block.
- **Lime ink (`#556200`):** The darkened form of lime that achieves AA on light background
  (Hermes's `accent-ink-light` logic). Lime itself is not used as text
  on a light background.
- **Paper / soft (`#f2f2f2`, `#fdfdfd`):** The soft background of light panels.
- **Navy (`#07071a`) + panel (`#0d0d1e`):** Dark panels and top bar.
- **Ink ladder:** Main text full ink, secondary `%72`, quietest `%60`.
  Never goes below %60 (Hermes's LB-08 rule).

## Typography

- **Oswald 400:** Headings, `clamp(2.2rem, 4.5vw, 3.4rem)`, uppercase,
  tight tracking. Display is always Oswald; body is never display.
- **EB Garamond italic 500:** The single accent word inside a heading (`büyürken` quoted example word).
  At most a few times on the page in total.
- **Mona Sans 400/500:** Body text.
- **JetBrains Mono 700:** Signal only — eyebrow labels, buttons,
  nav, section numbers (`#1`), terminal. Mono is not used everywhere.

## Layout

- Single column, 1180px content width, 24px side gutter.
- Panels full width, cornerless, 1px hairline between them. No scroll-snap.
- Features are not floating cards; a hairline-framed cell grid with 1px gaps.
- Hero: text on the left, square logo on the right (10px matte inside, lime offset
  line outside). Stacked on mobile.

## Elevation & Depth

No shadows. Depth is built only with background steps (paper → navy-panel → navy-raised)
and 1px hairlines. No glass/blur (glassmorphism).

## Shapes

Radius says what the thing is: chip 2px, button/input 3px, card/terminal
4px, at most surface 6px. Panel and section corners are 0px (in Hermes desktop the
panel is 9px; a deliberate deviation for marketing-page sharpness). No pill buttons.

## Components

- `button-primary`: lime background, navy mono uppercase text, 3px corner,
  `#d9ec2e` on hover, `scale(0.98)` on active.
- Terminal: navy body, mono "Discord / Bağlı" quoted UI strip on top, lime `f.`
  prefix. Traffic lights are square and single-colored (status signs, not decoration).
- Nav: flat navy bar; 2px lime underline on the active link; logo Oswald,
  mono "DISCORD BOT" beneath it.

## Do's and Don'ts

- Don't spread lime as a background color; the background is lime nowhere except the single-block CTA.
- Don't use lime text on a light background; use `lime-ink`.
- Don't grow corners: there is no radius above 6px in this language.
- Don't add gradients, blur, or shadows; depth comes from background steps.
- Don't use mono in body text; signal and terminal only.
- Don't add number/icon decoration: a cell stands only if number + icon + heading make sense together.

## Motion

120ms fast state transitions, single easing. Section entrances are light with framer-motion
(opacity + 24-30px). Everything turns off under `prefers-reduced-motion`.

### Discovery hooks (Watermelon + Anime.js referenced)

- **Scroll progress:** fixed 2px lime line (`useScroll` + spring), below the nav.
- **Command ticker:** navy background, mono commands, lime square separators;
  30s linear scroll, pauses on hover. This is the sole exception to the infinite-loop ban
  and turns off together with the caret under reduced-motion.
- **Hero:** heading lines slide in through a mask; logo/text get slight scroll-linked
  parallax (logo +48px, text −24px); "Keşfetmek için kaydır" (scroll to explore) quoted UI line at the bottom.
- **Terminal typewriter:** the command is typed when it enters view (55ms/char), the square
  caret blinks, the reply then arrives with opacity.
- **Counters:** 100+ commands / 18 panel pages / 6 featured systems; counts up from 0
  when in view, single easing, 1s.

The Anime.js (v5) `onScroll` + timeline pattern was referenced, but no second
animation engine was added: framer-motion already does the same work (scroll-linked, stagger,
inView).
