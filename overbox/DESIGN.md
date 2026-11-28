---
name: Overbox
description: Seu PC virou console. The home screen of a console, running on the customer's own PC.
colors:
  accent: "#00ff41"
  accent-ink: "#04140a"
  accent-dim: "rgba(0,255,65,.14)"
  guide-green: "#2fb46a"
  focus-green: "#2fe86b"
  update-amber: "#ffb020"
  error-red: "#ff5a5a"
  console-black: "#07080a"
  rail-graphite: "#0b0d10"
  panel-slate: "#111419"
  second-fill: "#14171c"
  raised-slate: "#171b21"
  hairline: "rgba(255,255,255,.07)"
  hairline-strong: "rgba(255,255,255,.12)"
  screen-white: "#eef1f4"
  soft-silver: "#b9c0c8"
  muted-steel: "#7c858f"
typography:
  display:
    fontFamily: "Chakra Petch, Segoe UI, sans-serif"
    fontSize: "58px"
    fontWeight: 700
    lineHeight: 0.98
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Chakra Petch, Segoe UI, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    letterSpacing: "0.08em"
  title:
    fontFamily: "Chakra Petch, Segoe UI, sans-serif"
    fontSize: "13.5px"
    fontWeight: 600
    lineHeight: 1.22
    letterSpacing: "0.02em"
  button:
    fontFamily: "Chakra Petch, Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    letterSpacing: "0.14em"
  body:
    fontFamily: "Manrope, Segoe UI, sans-serif"
    fontSize: "15px"
    fontWeight: 500
    lineHeight: 1.55
  label:
    fontFamily: "Manrope, Segoe UI, sans-serif"
    fontSize: "10.5px"
    fontWeight: 600
    letterSpacing: "0.12em"
  numeric:
    fontFamily: "JetBrains Mono, Consolas, monospace"
    fontSize: "11.5px"
    fontWeight: 500
  logo:
    fontFamily: "Anton, Impact, sans-serif"
    fontSize: "25px"
    fontWeight: 400
    letterSpacing: "0.005em"
rounded:
  xs: "6px"
  sm: "9px"
  md: "10px"
  lg: "12px"
  xl: "14px"
spacing:
  xs: "6px"
  sm: "10px"
  md: "14px"
  lg: "18px"
  xl: "28px"
components:
  button-play:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    typography: "{typography.button}"
    rounded: "{rounded.lg}"
    padding: "0 30px 0 24px"
    height: "52px"
  button-second:
    backgroundColor: "{colors.second-fill}"
    textColor: "{colors.screen-white}"
    rounded: "{rounded.lg}"
    padding: "0 20px"
    height: "52px"
  button-small:
    backgroundColor: "transparent"
    textColor: "{colors.screen-white}"
    rounded: "{rounded.md}"
    padding: "0 14px"
    height: "38px"
  button-small-hover:
    backgroundColor: "{colors.raised-slate}"
  button-small-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.md}"
    padding: "0 14px"
    height: "38px"
  chip:
    backgroundColor: "rgba(11,13,16,.55)"
    textColor: "{colors.soft-silver}"
    typography: "{typography.label}"
    rounded: "{rounded.xs}"
    padding: "5px 9px"
  game-card:
    backgroundColor: "{colors.panel-slate}"
    textColor: "{colors.screen-white}"
    typography: "{typography.title}"
    rounded: "{rounded.xl}"
  rail-button:
    backgroundColor: "transparent"
    textColor: "{colors.muted-steel}"
    rounded: "{rounded.lg}"
    size: "48px"
  rail-button-hover:
    backgroundColor: "{colors.panel-slate}"
    textColor: "{colors.soft-silver}"
  search-field:
    backgroundColor: "{colors.panel-slate}"
    textColor: "{colors.screen-white}"
    rounded: "{rounded.sm}"
    padding: "0 12px"
    height: "34px"
  download-dock:
    backgroundColor: "{colors.panel-slate}"
    textColor: "{colors.screen-white}"
    rounded: "{rounded.xl}"
    padding: "0 10px"
    height: "64px"
---

# Design System: Overbox

## Overview

**Creative North Star: "The Console Home Screen" ("A tela inicial do console")**

Overbox should feel like turning on a PlayStation or an Xbox, not like opening a PC utility.
- The game's art is the room: a large banner fills the top of every screen, with the title set big over it.
- A shelf of 4:5 covers sits underneath, and the near-black interface steps back so the art can speak.
- Everything is built to be read and chosen from the couch with a gamepad, and still feels precise with a mouse at the desk.

The palette is a dark tonal stack (four near-black layers) with a single electric green that belongs only to action: the Play button, progress, the selected cover. Type is split by job:
- Chakra Petch, a squared techno face, for titles, buttons and section heads, set in uppercase with open tracking.
- Manrope for reading.
- JetBrains Mono for every number that changes (sizes, speeds, percentages).
- Anton for the OVERBOX wordmark only.

Interaction is firm, like pressing a physical controller button: the response is immediate and decisive, never springy or floaty. Overbox is a sister of the Overise launcher and shares the green, but it must keep its own console identity rather than read as a copy.

**Key Characteristics:**
- Art-first: one big game banner per screen, UI chrome recedes into near-black layers.
- One action color (#00ff41), used for doing, never for decorating.
- Uppercase Chakra Petch for anything you press or scan; Manrope for anything you read.
- Gamepad-first focus: a thick visible focus ring and a selected cover that grows.
- Firm, quick feedback; no bounce, no glow, no glass.

## Colors

A console-black tonal stack with one electric green reserved for action.

### Primary
- **Arcade Phosphor Green** (#00ff41): the Play button, primary small buttons, progress fill, the selected cover ring, the "BOX" of the wordmark and the active rail item. It is the only saturated color on a normal screen.
- **Circuit Ink** (#04140a): text and icons sitting on Arcade Phosphor Green. Never use white on the green.
- **Green Wash** (rgba(0,255,65,.14)): tinted backgrounds behind green status, at very low strength.

### Secondary
- **Guide Green** (#2fb46a): the softer green of the onboarding tour and help balloons only, so teaching never competes with the Play action.
- **Pad Focus Green** (#2fe86b): the focus outline when the customer navigates with a gamepad.

### Tertiary
- **Update Amber** (#ffb020): "update available" states (the secondary button turns amber).
- **Error Red** (#ff5a5a): destructive actions and errors (uninstall, failed download).

### Neutral
- **Console Black** (#07080a): the page background behind everything.
- **Rail Graphite** (#0b0d10): the left navigation rail.
- **Panel Slate** (#111419): cards, the search field, the download dock, toasts and dialogs.
- **Second Fill** (#14171c): the fill of secondary buttons beside Play.
- **Raised Slate** (#171b21): hover and the "on" segment of filters.
- **Hairline** (rgba(255,255,255,.07)) and **Hairline Strong** (rgba(255,255,255,.12)): dividers and component borders. Borders are always white at low alpha, never gray hex.
- **Screen White** (#eef1f4): primary text.
- **Soft Silver** (#b9c0c8): descriptions, ledes and secondary text.
- **Muted Steel** (#7c858f): labels, placeholders and inactive navigation.

### Named Rules
**The One Green Rule.** Arcade Phosphor Green means "do this". A screen has one primary green action; the green never fills a background, a heading or a decoration.

**The Tonal Stack Rule.** Depth between UI layers comes from the four near-black steps (Console Black, Rail Graphite, Panel Slate, Raised Slate) and white hairlines, not from new colors.

## Typography

**Display Font:** Chakra Petch (with Segoe UI, sans-serif)
**Body Font:** Manrope (with Segoe UI, sans-serif)
**Label/Mono Font:** JetBrains Mono (with Consolas, monospace) for numbers; Anton (with Impact) for the wordmark only.

**Character:** a squared, slightly technical display face that reads like console UI and box art, paired with a warm, open grotesque for anything longer than a label.

### Hierarchy
- **Display** (700, 58px, line-height 0.98, uppercase, -0.01em): the selected game's title over its banner. In TV/row mode it scales with the viewport (clamp(40px, 6.2vh, 82px)).
- **Headline** (600, 18px, uppercase, 0.08em): shelf and section heads ("Sua biblioteca").
- **Title** (600, 13.5px, line-height 1.22, 0.02em): game names on covers and in lists.
- **Button** (700, 15px, uppercase, 0.14em): Play and secondary actions.
- **Body** (500, 15px, line-height 1.55, max 46 to 58ch): game descriptions (ledes) and dialog text, in Soft Silver.
- **Label** (600, 10.5px, uppercase, 0.12em): fact labels (Idioma, Desempenho, Ano) and chips, in Muted Steel.
- **Numeric** (500, 11.5px, tabular figures): download sizes, speeds, progress.

### Named Rules
**The Press-or-Read Rule.** Uppercase Chakra Petch is for what the customer presses or scans; anything they read in sentences is Manrope in sentence case.

**The Couch Distance Rule.** Functional text stays at 11px or more, and TV mode scales type with the viewport. The 7.5px "GAMES" under the wordmark and the 10.5px labels are incumbent values to raise, not a precedent.

## Layout

- **App frame:** a fixed 76px left rail plus a main area (grid 76px / 1fr, full viewport height). Each view scrolls inside the main area.
- **Library:** a feature zone on top (banner art, display title, lede, facts row, actions), then a shelf. The shelf is a grid of 4:5 covers (auto-fill, min 200px, gap 18px) with a head row of title, count and segmented filters aligned right.
- **Row/TV mode:** the shelf becomes a single horizontal row. Type and buttons scale with viewport height, so the screen works at 10-foot distance.
- **Spacing rhythm:** steps of 6, 10, 14, 18 and 28px. Facts are spaced 28px apart and the download dock floats 18 to 28px from the edges.
- **Narrow layouts:** settings grids drop to one column under 760px.

## Elevation & Depth

Hybrid: the base is flat tonal layering (the near-black stack plus hairline borders). Only surfaces that float above content get deep, soft black shadows. Shadows are always black, never colored.

### Shadow Vocabulary
- **Cover lift** (`box-shadow: 0 14px 30px rgba(0,0,0,.45)`): game covers on the shelf.
- **Float** (`box-shadow: 0 18px 40px rgba(0,0,0,.5)`): the download dock and toasts.
- **Dialog** (`box-shadow: 0 30px 60px rgba(0,0,0,.6), 0 0 0 1px rgba(255,255,255,.1)`): modals and the game settings window.
- **Selected cover** (`box-shadow: inset 0 0 0 2px #00ff41, 0 0 0 4px rgba(0,255,65,.12)`): the cover currently chosen in grid mode. In row/TV mode selection is shown by scale (1.07) and the others dim to 74% brightness instead.

### Named Rules
**The No-Glow Rule.** No zero-offset or colored box-shadows on buttons, bars or text. The incumbent green glow under Play (`0 10px 30px rgba(0,255,65,.22)`) and on progress fills (`0 0 10px rgba(0,255,65,.6)`) is legacy to remove.

## Shapes

Softly squared: corners from 6px on small tags up to 14px on covers and floating panels, never pills.
- Platform tags and thumbnails use 6px.
- The search field uses 9px, small buttons and filters 10px, and Play, secondary buttons and rail buttons 12px.
- Covers and the dock use 14px.
- Progress bars are thin (4 to 6px) with half-height rounding.
- Covers fill their card edge to edge with no inner frame or blurred border.

## Components

### Buttons
Firm and decisive, like a controller button.
- **Shape:** softly squared (12px on large buttons, 10px on small).
- **Play (primary):** Arcade Phosphor Green fill with Circuit Ink text, Button typography, 52px tall, padding 0 30px 0 24px, a play triangle before the label. Hover brightens slightly (brightness 1.06).
- **Secondary:** Second Fill with a Hairline Strong border and Screen White text, 52px tall, same typography. Hover strengthens the border to 25% white. The "update" variant turns border and text Update Amber.
- **Small:** 38px tall, transparent with a Hairline Strong border; hover fills Raised Slate. A green small-primary variant exists for confirmations; the destructive variant uses Error Red text.
- **Focus:** keyboard shows a 2px green outline offset 2px; gamepad shows a 3px Pad Focus Green outline offset 3px.

### Chips
- **Style:** Label typography in Soft Silver, 1px Hairline Strong border, 6px corners, a translucent near-black fill.
- **Platform chip:** Screen White text with a stronger (22% white) border. On covers the platform tag is JetBrains Mono 10px on Rail Graphite.

### Cards / Containers
- **Game cover:** 4:5 aspect ratio, 14px corners, Panel Slate behind the art, Cover lift shadow.
  - The name (Title) and install state sit at the bottom over the art.
  - Hover lifts the card 4px (0.2s).
- **Panels and dialogs:** Panel Slate on a 60% black scrim, Dialog shadow, 12 to 16px corners.

### Inputs / Fields
- **Search:** 34px tall, Panel Slate fill, Hairline border, 9px corners, magnifier icon and a keyboard hint. When focused the border turns 40% green.
- **Text fields** (login email): the border turns full green on focus.

### Navigation
- **Rail:** Rail Graphite column with the OB monogram on top and 48px square icon buttons (12px corners) in Muted Steel. Hover fills Panel Slate and lightens the icon; the active item is green.
- **Filters:** segmented control on Panel Slate (10px corners, 3px inset). The "on" segment is Raised Slate with an inset hairline and Screen White text.

### Download Dock
A floating 64px bar pinned to the bottom of the library: cover thumbnail, game name and status, a thin green progress track, and JetBrains Mono numbers (done / total, speed). It uses Panel Slate, a Hairline Strong border, 14px corners and the Float shadow. In TV mode it rises above the controller hint bar.

### TV Mode
The library in row mode, full screen, with the rail kept. It shows a clock on top and a bottom hint bar with controller glyphs (Selecionar, Voltar, Sair do modo TV), and it is entered with the controller's middle button. The selected cover grows; the others dim.

## Do's and Don'ts

### Do:
- **Do** let one large game banner lead every screen and keep the chrome in the near-black tonal stack.
- **Do** reserve #00ff41 for the single primary action, progress and selection (The One Green Rule).
- **Do** set titles, buttons and section heads in uppercase Chakra Petch and reading text in Manrope sentence case (The Press-or-Read Rule).
- **Do** show every changing number in JetBrains Mono with tabular figures.
- **Do** keep every control reachable by gamepad with the visible 3px focus outline, and scale type in TV mode.
- **Do** keep press feedback immediate and firm (state changes within about 150ms, ease-out).

### Don't:
- **Don't** add glow: no zero-offset or green box-shadows on buttons, progress bars or text (The No-Glow Rule).
- **Don't** use gradient-filled text, thick one-side accent borders, blur/glass panels or pill-shaped buttons.
- **Don't** use bounce or elastic easing; the incumbent overshoot curve (cubic-bezier(.2,.9,.3,1.25)) is legacy.
- **Don't** set functional text below 11px (The Couch Distance Rule).
- **Don't** make Overbox look like the Overise launcher or site beyond the shared green; the console home screen is its own identity.
- **Don't** frame covers with blurred borders or inner frames; art fills the card edge to edge.
