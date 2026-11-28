# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Two audiences with about equal weight in sales (confirmed by the owner, 05/11/2026):

- **PC gamers without a console.** They play on a Windows PC, never owned a PS4 or Switch, and want the console exclusives (God of War III, Bloodborne, Zelda) without buying a video game.
- **Nostalgic adults.** They grew up with Super Nintendo, Mega Drive and the Brazilian video rental shop ("locadora") and want those classics back on the PC.

Both are Brazilian and read Portuguese (pt-BR). Most reach the sales page from Instagram/Meta ads, on a phone, inside the in-app browser.

## Product Purpose

Overbox turns the customer's own PC into a full console. It is a Windows program (hub) that installs and opens console games with one click:
- native ports and recompilations of console exclusives;
- a retro section with thousands of classics.

Success for the customer is the moment the PC "becomes" a console: they grab the controller, press the middle button and play from the couch. Slogan, used in all copy: **"seu PC virou console"**.

## Positioning

What competitors (GP Box, Sam Box, GGBox) cannot truthfully say, as chosen by the owner:

1. **Games that never came out for PC.** Console exclusives that only existed on PlayStation, Nintendo or Xbox now run on the PC. Check each title before using it in this claim. Some games had a PC version: Forza Horizon 3 and Forza Motorsport 6 did, so they do not qualify.
2. **A real console experience.** TV mode opens with the controller's middle button (PS, Xbox or Home). The whole program can be used with the controller only. Each game has its own settings menu (FPS, resolution, effects, language) with no file editing.

Competitors fight a number war (7 to 10 thousand games, "from Atari to PS5"). Overbox does not win on count and should not compete on it.

## Operating Context

- **The program:** Windows desktop app (C# WinForms + WebView2) whose screens are HTML/CSS/JS in `ui/`.
  - It is used at a desk with mouse and keyboard, and from the couch on a TV in TV mode with a gamepad (10-foot use).
  - Screens: Library (grid or row), Retrô (console list, then games), Downloads, Settings, game settings window, pause menu inside retro games (F1 or Select+Start), help drawer, onboarding tour.
  - Screens can be updated online without reinstalling (`publicar_app.py telas`).
- **The sales site:** overboxstore.com.br, React/Vite in `site-overbox/`, published to Cloudflare R2. Checkout is GGCheckout.
  - A new direction mirrors the program's own look; its preview lives in `site-app-previa/` and is NOT published.
- **After purchase:**
  1. The access link arrives by email and points to the member area (overboxstore.com.br/membros/basico or /avancado).
  2. The customer downloads the installer.
  3. They log in with the purchase email.
  4. They pick a game, click Install, then Play.

## Capabilities and Constraints

- **Plans** (one-time payment, no subscription, 7-day refund guarantee):
  - **Básico R$ 19,97** (shown "de R$ 39,97"): the retro classics.
  - **Avançado R$ 49,97** (shown "de R$ 99,97"): everything in Básico plus all PS4, Switch and Xbox 360 exclusives.
- **Catalog (live data, never hardcode new numbers without checking):**
  - About 26 native games (PS4, Switch, Xbox 360, PS2, Wii, 3DS, GameCube, Xbox).
  - Retro: 5,825 classics across 41 consoles. The site shows "mais de 5.800" and "41 consoles".
  - The retro catalog is nearly complete for SNES (1,002), Mega Drive (945), NES (710) and Atari 2600 (468), and thin for PS1, PS2, N64, GBA and DS.
- **License:** one PC per purchase email. Support can move it to a new PC. Offline play works for up to 7 days since the last login.
- **New games** appear in the program without paying more (Básico: new classics; Avançado: new games).
- **"Adicionar à Steam"** puts Overbox games in the Steam library.
- **Controllers:** any controller works (PlayStation, Xbox, Switch Pro, generic); keyboard and mouse also work.
- **Claims that must never be made:**
  - "Any game from any listed console". It is false because retro coverage is partial.
  - Games that are not in the real catalog. The marketing build's 213-game list includes "coming soon" and recomp titles that do not install.
  - Invented numbers or reviews.

## Brand Commitments

- **Name and logo:** OVERBOX in Anton, "OVER" white and "BOX" green (#00ff41), with small "GAMES" letter-spaced below.
- **Language and voice:** Portuguese (pt-BR) only. The voice is human and casual, the way the owner writes (pra, tá, a gente). Short sentences.
- **Copy rules:** no em dash (—) and no decorative emoji in any copy.
- **No "AI look":** owner rejects generic AI-made layouts ("cara de Claude"): eyebrow kicker lines, stat-strip boxes, two-tone headlines, checklist pricing cards, navy + Inter. In the app, no blur, glow, pills or all-caps decoration; solid colors.
- **Sales site:**
  - Must not look like the Overise site (sister brand). Customers in the same ad auction must not confuse the two.
  - It should feel less like a product listing and more like the achievement of turning the PC into a full console.
- **Overise:** Overbox was developed by Overise, which has a community of more than 10,000 members (owner's figure). Say this on the site as a trust fact; the owner does not treat it as the main differentiator.
- **Nintendo** (Zelda, Mario, Pokémon) may be featured on the site only, never in ads or ad videos. The marketing build hides Nintendo games from the library; the Retrô section keeps Nintendo.

## Evidence on Hand

- **Real testimonials:**
  - 5 WhatsApp screenshots and 2 vertical videos from early customers in the group, in `site-overbox/src/assets/depoimentos/`. Phone numbers are covered; the team member's print is excluded.
  - 6 social cards on the GGCheckout checkouts (images in R2 `_checkout/depoimento_1..6.jpg`).
- **Real program screenshots** (no sizes, no version numbers, real catalog) in `site-app-previa/img/` (library, game settings, TV mode).
- **Game art** comes from the program's catalog (`catalogo.json` on the site's own domain).
- **Support:** WhatsApp wa.me/5568999215897. Overbox WhatsApp group exists.
- **Absent, do not fabricate:**
  - star ratings or review counts;
  - sales numbers;
  - press;
  - benchmark FPS beyond what each game's catalog entry states.

## Product Principles

1. **Show the PC becoming a console, don't just say it.** The slogan alone does not differentiate, because GGBox says something close to it.
2. **Only promise what installs.** Every game, number and feature shown must be in the live catalog and work today.
3. **The controller is first-class.** Everything must work from the couch with a gamepad, not only with the mouse.
4. **Zero setup for the customer.** Never ask them to configure an emulator, BIOS or files; the program does it.
5. **Its own identity.** Overbox is a sister of Overise, not a copy of it.

## Accessibility & Inclusion

The program must stay fully navigable by gamepad and by keyboard, with a visible focus state, including in TV mode at 10-foot distance. Sales copy targets phone-sized screens first.
