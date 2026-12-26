# AI With Aftab — Canonical Social Media & Carousel Visual Style Guide
> **Source of Truth:** Extracted directly from `ai_with_aftab_antigravity_5features_guide.pdf` (`guide.html`).  
> **Target Pipeline:** `aiwithaftab-autopost` (Daily Facebook, Instagram, LinkedIn Carousels, Posters & Guides for **@ai_with_aftab** / **@aiwithaftab**).  
> **Status:** Active mandatory design system for all dark-tech social media posts, carousels, posters, and PDF guides.

---

## 1. Canvas & Aspect Ratios
| Format | Dimensions | Aspect | Notes |
| --- | --- | --- | --- |
| **Carousel / Guide / Poster / IG & LI Feed** | `1080 × 1350 px` (`810 × 1013.04 pt`) | `4:5` | Primary PDF & feed standard (`@page { size: 1080px 1350px; margin: 0; }`) |
| **Reels / Stories / Shorts / Vertical Thumbnails** | `1080 × 1920 px` | `9:16` | Safe top `35%` clear over talking heads; bottom UI margin clear |
| **Square Post (Optional)** | `1080 × 1080 px` | `1:1` | Scale inner padding proportionally (`~56px`) |

---

## 2. Exact Color System (Hex & RGBA Tokens)
### Backgrounds & Surfaces
| Token | Value | Usage |
| --- | --- | --- |
| `--bg-obsidian` | `#050507` | Primary page/canvas background (deep obsidian black) |
| `--surface-card` | `#0D141D` | Standard content card background |
| `--surface-pill` | `rgba(13, 21, 31, 0.92)` | Top brand lockup pill background |
| `--surface-code` | `#06090E` | Terminal / copy-paste prompt box interior |
| `--surface-logo-bg` | `#0A0E11` | Circular logo avatar backdrop |
| `--grid-line` | `rgba(255, 255, 255, 0.04)` | Subtle background blueprint grid lines |

### Ambient Radial Glows (Layered Over `#050507`)
```css
background:
  radial-gradient(circle at 16% 12%, rgba(14, 158, 248, 0.18) 0%, transparent 42%),
  radial-gradient(circle at 86% 88%, rgba(41, 197, 230, 0.14) 0%, transparent 40%),
  radial-gradient(circle at 84% 16%, rgba(229, 184, 42, 0.08) 0%, transparent 32%),
  #050507;
```

### Brand Accents & Semantic Colors
| Token | Value | Usage |
| --- | --- | --- |
| `--accent-cyan` | `#29C5E6` | Primary highlight headline word, borders, handle text, code accent, active progress bar |
| `--accent-blue` | `#0E9EF8` | Primary gradient start, logo ring, number chips |
| `--accent-cobalt` | `#1B6EC2` | Primary gradient end (with `#0E9EF8`) |
| `--accent-yellow` | `#F9DF50` | Kickers, badges, CTA button fill, prompt highlights, featured borders |
| `--accent-gold` | `#E5B82A` | Secondary gold gradient end, page counter pill text, gold card border |
| `--accent-success` | `#00C853` | Checkmark circle fills (`✓`) |
| `--border-cyan` | `rgba(41, 197, 230, 0.34)` | Default card border (`2px solid`) |
| `--border-cyan-soft` | `rgba(41, 197, 230, 0.40)` | Top brand pill border (`1.5px solid`) |
| `--border-cyan-pill` | `rgba(41, 197, 230, 0.45)` | Tag pill & prompt box border (`1.5px–1.8px`) |
| `--border-yellow-soft` | `rgba(249, 223, 80, 0.55)` | Featured/gold prompt box border (`1.8px solid`) |
| `--border-gold-badge` | `rgba(229, 184, 42, 0.45)` | Page badge border (`1.5px solid`) |
| `--bg-gold-tint` | `rgba(229, 184, 42, 0.12)` | Page badge fill (`1 / 5`) |
| `--bg-cyan-tint` | `rgba(14, 158, 248, 0.16)` | Formula pill fill |
| `--divider-subtle` | `rgba(255, 255, 255, 0.10)` | Bottom footer top divider (`1px solid`) |
| `--dot-inactive` | `rgba(255, 255, 255, 0.20)` | Inactive pagination dot |

### Text Colors
| Token | Value | Usage |
| --- | --- | --- |
| `--text-white` | `#FFFFFF` | Headlines, card titles, primary labels |
| `--text-body` | `#CBD5E1` | Body descriptions, subtitles |
| `--text-body-bright` | `#E2E8F0` | Code/prompt text, checklist copy |
| `--text-muted` | `#94A3B8` | Footer secondary copy, row sub-descriptions |
| `--text-dark-on-yellow` | `#050507` | Text inside `#F9DF50` kickers, badges, CTA buttons, yellow chips |

> **Print / PDF Export Safety Rule:** Avoid `background-clip: text` gradients inside headless Chrome PDF printing (can render a faint 1px hairline artifact). Use solid **`#29C5E6`** with soft `text-shadow: 0 0 36px rgba(41, 197, 230, 0.28)` for hero accent display words.

---

## 3. Typography System (Exact Local Font Files)
All fonts live in `assets/fonts/`:

| Role | Font Family | File | Weight / Style | Size (`1080×1350`) | Line Height | Tracking |
| --- | --- | --- | --- | --- | --- | --- |
| **Cover Hero Title** | `Archivo Black` | `ArchivoBlack-Regular.ttf` | `900` Normal | `86px` | `0.96` | `-2.4px` |
| **Slide Headline** | `Archivo Black` | `ArchivoBlack-Regular.ttf` | `900` Normal | `58px` | `1.02` | `-1.4px` |
| **Card Title** | `Archivo Black` | `ArchivoBlack-Regular.ttf` | `900` Normal | `26px` | `1.10` | `-0.3px` |
| **Brand Name** | `Archivo Black` | `ArchivoBlack-Regular.ttf` | `900` Normal | `22px` | `1.05` | `0px` |
| **CTA Button** | `Archivo Black` | `ArchivoBlack-Regular.ttf` | `900` Normal | `20px` | `1.0` | `0px` |
| **Cover Subtitle** | `Inter` | `Inter.ttf` | `400–500` Normal | `29px` | `1.38` | `0px` |
| **Checklist Item** | `Inter` | `Inter.ttf` | `400 / 700` Normal | `20px` | `1.38` | `0px` |
| **Card Body Copy** | `Inter` | `Inter.ttf` | `500 / 700` Normal | `19px` | `1.44` | `0px` |
| **Feature Row Sub** | `Inter` | `Inter.ttf` | `500` Normal | `17px` | `1.35` | `0px` |
| **Kicker Badge** | `JetBrains Mono` | `JetBrainsMono-Bold.ttf` | `700` Uppercase | `17px` | `1.0` | `+1.6px` |
| **Page Counter** | `JetBrains Mono` | `JetBrainsMono-Bold.ttf` | `700` Normal | `20px` | `1.0` | `0px` |
| **Code / Prompt Text** | `JetBrains Mono` | `JetBrainsMono-Regular.ttf` / `Bold` | `400 / 700` | `15px` | `1.48` | `0px` |
| **Prompt Label** | `JetBrains Mono` | `JetBrainsMono-Bold.ttf` | `700` Uppercase | `12px` | `1.0` | `+1.2px` |
| **Tag Pill / Mini Badge** | `JetBrains Mono` | `JetBrainsMono-Bold.ttf` | `700` Uppercase | `13px–14px` | `1.0` | `0px` |
| **Editorial Accent (Alt)** | `Instrument Serif` | `InstrumentSerif-Italic.ttf` | Italic | Optional | `1.05` | `0px` |
| **Footer Label** | `JetBrains Mono` | `JetBrainsMono-Regular.ttf` | `400 / 700` | `16px` | `1.0` | `0px` |

---

## 4. Exact Spacing, Grid, Borders & Radii (`1080×1350`)
- **Outer Page Padding:** `58px 66px 52px 66px` (`top right bottom left`)
- **Vertical Flex Distribution:** `display: flex; flex-direction: column; justify-content: space-between;` (middle content vertically centered via `margin: auto 0;`)
- **Blueprint Grid Tile:** `background-size: 64px 64px;`, `1px` lines in `rgba(255, 255, 255, 0.04)`
- **Header Brand Pill:** `padding: 9px 24px 9px 11px; gap: 14px; border-radius: 999px; border: 1.5px solid rgba(41, 197, 230, 0.40);`
  - Logo Avatar: `44 × 44 px`, `border-radius: 50%`, `object-fit: contain; padding: 3px; background: #0A0E11; border: 1.5px solid #0E9EF8;`
- **Page Counter Pill (`1 / 5`):** `padding: 9px 20px; border-radius: 999px; border: 1.5px solid rgba(229, 184, 42, 0.45);`
- **Kicker Pill:** `padding: 7px 18px; border-radius: 6px; margin-bottom: 16px;`
- **Headline Bottom Margin:** `24px` (content slides) / `22px` (cover title)
- **Standard Card:** `padding: 26px 30px; border-radius: 22px; border: 2px solid rgba(41, 197, 230, 0.34); box-shadow: 0 18px 36px rgba(0, 0, 0, 0.42);`
  - Featured/Gold Variant: `border-color: #E5B82A;`
- **Card Header Row:** `display: flex; align-items: center; gap: 14px; margin-bottom: 10px;`
  - Number Chip (`1`, `01`, `★`, `✓`): `min-width: 44px; height: 44px; border-radius: 12px; font-size: 21px;` (Blue gradient `#0E9EF8 → #1B6EC2`, or Yellow gradient `#F9DF50 → #E5B82A` with `#050507` text)
  - Right-aligned Tag Pill: `padding: 4px 12px; border-radius: 99px; border: 1.5px solid rgba(41, 197, 230, 0.45);`
- **Card Stack Gap:** `18px` default (`24px` for 2-card prompt slides, `15px` for 5-row cover list)
- **Feature List Row (`Cover`):** `padding: 18px 26px; border-radius: 16px; border: 1.8px solid rgba(41, 197, 230, 0.34); gap: 18px;`
- **Prompt / Terminal Box:** `padding: 16px 20px; border-radius: 14px; border: 1.8px solid rgba(249, 223, 80, 0.55); background: #06090E; margin-top: 8px;` (`.cyan` variant uses `rgba(41, 197, 230, 0.55)`)
- **Formula Pills (5-col row):** `gap: 10px; padding: 14px 8px; border-radius: 12px; border: 1.5px solid #29C5E6; background: rgba(14, 158, 248, 0.16);`
- **Checklist Rows:** `gap: 14px;`; checkmark circle `28 × 28 px`, `#00C853` fill, `#050507` text
- **CTA Outro Panel:** `padding: 28px 34px; border-radius: 26px; border: 2px solid #29C5E6; gap: 22px; background: linear-gradient(135deg, rgba(14, 158, 248, 0.22) 0%, rgba(13, 20, 29, 0.96) 65%);`
  - Emblem: `92 × 92 px`, `object-fit: contain;`
  - Button: `padding: 16px 28px; border-radius: 999px; background: #F9DF50; color: #050507;`
- **Bottom Footer Bar:** `padding-top: 20px; border-top: 1px solid rgba(255, 255, 255, 0.10);`
  - Pagination dots: `9px` inactive circle (`rgba(255,255,255,0.20)`), active pill `width: 38px; height: 9px; background: linear-gradient(90deg, #0E9EF8 0%, #29C5E6 100%);`, gap `8px`.

---

## 5. Mandatory Brand & Rendering Rules
1. **Logo Preservation:** Always use `assets/ai_with_aftab_logo.png` at exact `1:1` aspect ratio (`object-fit: contain`, never stretched, never cropped).
2. **No Hype Fluff / No Fake Stats:** Keep every claim factual, concise, and copy-paste actionable.
3. **Zero Third-Party Branding:** Always sign headers/footers exclusively as **`AI With Aftab`** / **`@ai_with_aftab`** (or `@aiwithaftab` per platform handle).
4. **Vector Text Output:** Prefer HTML/CSS → headless Chrome `--print-to-pdf --no-pdf-header-footer` for PDFs (selectable crisp text!) and exact pixel-matched CSS/Pillow tokens for PNG feed posts & carousels.
5. **Visual QA Gate:** Render PNG previews of every generated slide/post and confirm zero clipping, zero text overlap, sharp contrast, and balanced breathing room before publishing.
