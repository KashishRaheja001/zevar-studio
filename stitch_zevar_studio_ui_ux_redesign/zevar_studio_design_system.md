---
name: "Zevar Studio Design System"
description: "Luxury editorial meets modern SaaS clarity for Zevar Studio, an AI-powered jewellery product photography platform."
---

## Overview

Zevar Studio bridges the visual restraint of fine jewellery houses with the clarity and precision of a modern creative studio tool. Designed for independent jewellers, wholesalers, manufacturers, and D2C jewellery brands across Indian and international markets, the interface prioritizes calm confidence, craftsmanship, and immediate legibility.

The aesthetic is **Minimalist Editorial Luxury**: warm ivory and pure white surfaces give jewellery photography room to breathe, deep charcoal anchors typography and primary actions, and champagne gold serves sparingly as a refined accent. The product never feels like a generic AI SaaS template, a chatbot, or a retail storefront—it feels like a private digital photography studio.

**Do's and Don'ts:**
- **Do** use warm ivory (`#F8F6F1`) and pure white (`#FFFFFF`) as primary surfaces with deep charcoal (`#242321`) for headings and primary actions.
- **Do** use champagne gold (`#C6A56B`) and muted gold (`#A88A54`) strictly as accents, borders, active indicators, and subtle highlights.
- **Don't** use neon colors, purple or multi-stop AI gradients, glassmorphism (`backdrop-blur`), heavy drop shadows, or overly rounded pill-shaped cards.
- **Don't** use technical AI jargon (e.g., "prompts", "diffusion", "inference", "tokens") in customer-facing copy.

## Colors

A warm neutral palette inspired by raw silk, archival paper, and brushed 22k gold. User-specified brand hexes are preserved verbatim alongside contrast-verified semantic roles for light-mode studio and marketing surfaces.

```yaml
colors:
  warm-ivory: "#F8F6F1"
  soft-cream: "#F1EDE5"
  pure-white: "#FFFFFF"
  champagne-gold: "#C6A56B"
  muted-gold: "#A88A54"
  deep-charcoal: "#242321"
  secondary-text: "#77736D"
  light-border: "#E8E3DA"
  subtle-background: "#EFEBE3"
  light:
    primary: "#242321"
    on-primary: "#FFFFFF"
    primary-container: "#F1EDE5"
    on-primary-container: "#242321"
    secondary: "#755A28"
    on-secondary: "#FFFFFF"
    secondary-container: "#FFEED7"
    on-secondary-container: "#271900"
    surface: "#F8F6F1"
    on-surface: "#242321"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#EFEBE3"
    surface-container: "#F1EDE5"
    surface-container-high: "#E8E3DA"
    on-surface-variant: "#605E5B"
    outline: "#77736D"
    outline-variant: "#E8E3DA"
    success: "#3A684C"
    on-success: "#FFFFFF"
    success-container: "#CAFDD9"
    on-success-container: "#002110"
    warning: "#855303"
    on-warning: "#FFFFFF"
    warning-container: "#FFEEDE"
    on-warning-container: "#2A1700"
    error: "#93000A"
    on-error: "#FFFFFF"
    error-container: "#FFDAD6"
    on-error-container: "#410002"
    info: "#2B4963"
    on-info: "#FFFFFF"
    info-container: "#E7F2FF"
    on-info-container: "#001D31"
```

## Typography

**DM Serif Display** provides refined editorial authority for marketing headlines and section titles, while **Inter** handles all navigation, controls, pricing, descriptions, and application UI with crisp legibility. **DM Mono** is reserved for tabular credit counts, dimensions, and technical specs.

```yaml
typography:
  display-lg:
    fontFamily: "DM Serif Display"
    fontSize: 52px
    fontWeight: 400
    lineHeight: 58px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "DM Serif Display"
    fontSize: 32px
    fontWeight: 400
    lineHeight: 38px
    letterSpacing: -0.25px
  display-md:
    fontFamily: "DM Serif Display"
    fontSize: 40px
    fontWeight: 400
    lineHeight: 46px
    letterSpacing: -0.25px
  display-md-mobile:
    fontFamily: "DM Serif Display"
    fontSize: 28px
    fontWeight: 400
    lineHeight: 34px
    letterSpacing: -0.2px
  headline-lg:
    fontFamily: "DM Serif Display"
    fontSize: 34px
    fontWeight: 400
    lineHeight: 40px
    letterSpacing: -0.2px
  headline-lg-mobile:
    fontFamily: "DM Serif Display"
    fontSize: 26px
    fontWeight: 400
    lineHeight: 32px
    letterSpacing: -0.15px
  headline-md:
    fontFamily: "DM Serif Display"
    fontSize: 26px
    fontWeight: 400
    lineHeight: 32px
    letterSpacing: 0px
  headline-sm:
    fontFamily: "Inter"
    fontSize: 20px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.2px
  title-lg:
    fontFamily: "Inter"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: -0.1px
  title-md:
    fontFamily: "Inter"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-sm:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Inter"
    fontSize: 17px
    fontWeight: 400
    lineHeight: 27px
    letterSpacing: 0px
  body-md:
    fontFamily: "Inter"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 23px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Inter"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 19px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Inter"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Inter"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.3px
  label-sm:
    fontFamily: "Inter"
    fontSize: 11px
    fontWeight: 600
    lineHeight: 14px
    letterSpacing: 0.6px
  mono-sm:
    fontFamily: "DM Mono"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Marketing pages use a centered container up to `1240px` wide with `24px` mobile gutters and `48px` desktop gutters. Application workspaces use a fixed-rail or top-bar layout with generous breathing room around image canvases. All spacing follows an `8px` base scale (`4px` half-step for micro-alignments).

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section-sm: 48px
  section-lg: 80px
  page-margin: 24px
```

## Elevation & Depth

Zevar Studio relies on **tonal layering** and **low-contrast hairline outlines** (`#E8E3DA`) rather than drop shadows. Pure white (`#FFFFFF`) cards rest cleanly on warm ivory (`#F8F6F1`) or subtle background (`#EFEBE3`) sections. Shadows are used sparingly—only for floating previews, modals, and draggable comparison handles—with soft, warm-charcoal diffusion (`0 8px 24px -4px rgba(36, 35, 33, 0.08)`).

## Shapes

Corners are architectural and restrained—crisp enough for luxury editorial framing, soft enough for approachable SaaS controls. Avoid oversized pill-like card radii.

```yaml
rounded:
  none: 0px
  sm: 4px
  DEFAULT: 6px
  md: 8px
  lg: 12px
  full: 9999px
```

## Motion & Micro-interaction

Motion is quiet, deliberate, and tactile. Hover states and focus rings respond immediately; comparison sliders and preview modals glide smoothly without bounce or spring overshoot. Respect `prefers-reduced-motion` and animate only `transform`, `opacity`, and color.

```yaml
motion:
  state-change:
    duration: 150ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 240ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 160ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone:** Calm, expert, and plain-spoken—like a trusted studio photographer advising a jeweller. Never hype-driven, never robotic.
- **Capitalisation:** Sentence case for all headings, navigation items, buttons, and labels.
- **Terminology:** Always say "photo" or "image", "studio look" or "style", and "credits". Never say "AI prompt", "render", "inference", or "model".
- **Action Labels:** Verb-led and specific: "Create your first photo", "Explore the transformations", "Download studio image", "Buy credits".
- **Numbers:** Tabular figures (`tabular-nums`) for all credit counts, pricing, and image dimensions.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
- **Typography** → `@components/typography.html` — `typography-display`, `typography-body`, `typography-label`
