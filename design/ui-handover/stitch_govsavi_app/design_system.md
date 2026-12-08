---
name: "GovSavi AI — Bold Header"
description: "Voice-first Sri Lankan citizen services design system built for high legibility, calm contrast, and elder-friendly touch targets across Sinhala, Tamil, and English."
---

# GovSavi AI — Design System & Style Library

## Overview
GovSavi AI is a voice-first mobile application helping Sri Lankan citizens access government services in Sinhala, Tamil, and English. Because users include elderly rural citizens with weak eyesight using entry-level Android phones, every surface is calm, high-contrast, and generous in size.

The **Bold Header** style pairs a solid deep-green header (`#075043`)—housing the greeting and a prominent voice action—with a crisp white (`#FFFFFF`) and warm sand (`#FBF6EA`) body below. A thin, low-opacity Dumbara-weave / kolam-inspired gold band sits beneath the header as a subtle Sri Lankan craft signature, never behind text. Variety across screens comes from following the surface, button, and layout rules below, not from random mixing.

## Colors
Strict palette adherence: only the approved GovSavi AI colors are used. Semantic status colors (`success`, `warning`, `error`) are always paired with a Material Symbols Rounded icon and an explicit word label.

```yaml
colors:
  primary: "#075043"
  on-primary: "#FFFFFF"
  primary-dark: "#053C32"
  tint-light: "#F0F7F4"
  tint: "#DCEEE6"
  tint-alt: "#DFEEE8"
  gold-accent: "#D4A853"
  on-gold-accent: "#042F28"
  gold-text: "#8A6417"
  gold-tint: "#F7EDD3"
  background: "#FBF6EA"
  surface: "#FFFFFF"
  on-surface: "#0D1F1A"
  on-surface-variant: "#465C55"
  border: "#EADFC5"
  border-strong: "#CDB98C"
  success: "#15803D"
  on-success: "#FFFFFF"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  error: "#B91C1C"
  on-error: "#FFFFFF"
  dark-background: "#021D19"
  dark-surface: "#062A23"
  dark-raised: "#0B362D"
  dark-on-surface: "#ECF4F0"
  dark-on-surface-variant: "#A3B8B0"
  dark-primary: "#6CCFB0"
  dark-on-primary: "#03291F"
```

## Typography
**Google Sans** is used for English alongside **Noto Sans Sinhala** and **Noto Sans Tamil** for local scripts. Body text is 18px, small supporting text is 15px minimum, titles range from 22px to 28px, and display (`32–40px`, `display-lg-mobile` 32px on 390px screens) is reserved for special moments (Welcome, Receipt success). Never use ALL CAPS or positive letter-spacing on Sinhala or Tamil.

Icons: Material Symbols Rounded

```yaml
typography:
  display-lg:
    fontFamily: "Google Sans"
    fontSize: 36px
    fontWeight: 700
    lineHeight: 44px
    letterSpacing: 0px
  display-lg-mobile:
    fontFamily: "Google Sans"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 40px
    letterSpacing: 0px
  headline-lg:
    fontFamily: "Google Sans"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: 0px
  headline-md:
    fontFamily: "Google Sans"
    fontSize: 24px
    fontWeight: 700
    lineHeight: 32px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Google Sans"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Google Sans"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  body-md:
    fontFamily: "Google Sans"
    fontSize: 18px
    fontWeight: 400
    lineHeight: 26px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Google Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Google Sans"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  label-sm:
    fontFamily: "Google Sans"
    fontSize: 15px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
```

## Layout & Spacing
Designed for a 360px–390px mobile viewport with 20px horizontal side padding and a strict 8px spacing grid. Touch targets are at least 48px tall/wide, and primary action buttons are 56px tall and fully rounded (`rounded-full`). Keep at most one primary filled button per screen.

```yaml
spacing:
  xs: 4px
  sm: 8px
  md: 16px
  page: 20px
  lg: 24px
  xl: 32px
  section: 24px
  touch-min: 48px
  btn-height: 56px
```

## Elevation & Surface Styles
Four elevation levels establish hierarchy across calm surfaces:
- **Level 0 (Flat)**: `1px` `#EADFC5` border, no shadow — used for forms, checklists, questions, review cards, settings, and receipt details.
- **Level 1 (Elevated Card)**: `0 1px 3px rgba(13,31,26,0.08)` + `1px` `#EADFC5` border — used for Home, Activity, and GovAI service cards.
- **Level 2 (Floating Nav / Sheets)**: `0 8px 24px rgba(13,31,26,0.12)` — used for the floating bottom navigation bar (`12px` from edges, `26px` radius) and bottom sheets.
- **Level 3 (Active Voice / Modal)**: `0 16px 40px rgba(7,80,67,0.20)` — used for the active voice sheet or modal.

**Surface Styles & Glassmorphism Limits**:
- **Tonal (`#DFEEE8`)**: Everyday essentials tiles, `Continue draft` buttons, and secondary icon wells.
- **Solid Deep Green (`#075043` / `#053C32`)**: Home header, Welcome background, and active GovAI focus.
- **Glassmorphism (Strict Limits)**: White 14–18% opacity (`bg-surface/15`) over solid `#075043` or brand illustration with `backdrop-blur` (16–24px), `1px` white 30% border, `24px` radius, and white text (`>=4.5:1`). Floating bottom navigation bar uses 85% white fill (`bg-surface/85 backdrop-blur-lg`) floating `12px` from edges with `26px` radius (solid `#FFFFFF` in elder/high-contrast/low-bandwidth mode). Glass is **allowed ONLY** for: (1) Ask GovSavi panel on the green Home header, (2) floating bottom navigation bar, (3) overlays on special-moment screens (Welcome, Receipt success header), and (4) map controls. **NEVER** use glass on forms, questions, lists, settings, receipt details, long text, or glass-on-glass.

**Buttons**:
- **Primary filled**: `#075043` fill, `#FFFFFF` text, `56px` pill (max 1 per screen).
- **Gold accent**: `#D4A853` fill, `#042F28` (`on-gold-accent`) text, `56px` pill — used for warm voice action or celebratory `Download receipt` on Receipt.
- **Tonal**: `#DFEEE8` fill, `#075043` text — used for `Continue draft`.
- **Outlined**: `1.5px` `#075043` (or `#CDB98C` / white on dark) border — used for `Back` or `Go to activity`.

## Shapes
Use the radius scale strictly by component size, never at random:
- `8px` (`sm`): chips, small inputs
- `12px` (`DEFAULT` / `md`): inputs, small cards, icon wells
- `16px` (`lg`): list groups, standard cards, department tiles
- `24px` (`xl`): hero cards, bottom sheets, bento tiles
- `26px` (`nav`): floating bottom navigation bar
- `full`: pill buttons, search fields, status chips

```yaml
rounded:
  sm: 8px
  DEFAULT: 12px
  md: 12px
  lg: 16px
  xl: 24px
  nav: 26px
  full: 9999px
```

## Motion & Micro-interaction
Calm, immediate, and low-overhead for entry-level Android devices. No decorative loops or heavy animations.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: ease-out
```

## Voice & Content Strategy
Plain, respectful, and direct. Write in sentence case—never ALL CAPS. Every icon is paired with a clear text label. ID numbers are masked by default (`19••••••••78` or `•••• •••• 5678`). Never use placeholder words like "demo", "beta", or "coming soon".

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Footer** → `@components/Footer.html`
- **Header** → `@components/Header.html`
- **Navigationshell** → `@components/NavigationShell.html`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`

## Do's and Don'ts
- **Do**: Keep body text at 18px and small text at 15px minimum; use Material Symbols Rounded (outlined) with a text label for every icon; use at most one primary filled button per screen.
- **Do**: Place the thin Dumbara-weave gold band under the solid green header at low opacity, never behind text.
- **Do**: Restrict glassmorphism strictly to the Ask GovSavi panel on Home, the floating bottom navigation bar, special-moment overlays (Welcome, Receipt header), and map controls.
- **Don't**: Use glass on forms, questions, lists, settings, receipt details, long text, or glass-on-glass; don't use neumorphism, 3D blobs, stock photos, emoji, national flags, emblems, seals, religious symbols, or fake phone status bars.
- **Don't**: Use ALL CAPS or positive letter-spacing on Sinhala or Tamil.
