# DESIGN SYSTEM — Studio Sage

Locked v1.0 (11 Dec 2026). The source of truth for `frontend/styles/tokens.css` and the 3D campus materials.
Every text/background pair below was checked against WCAG 2.1 AA (≥ 4.5:1) on all three surfaces in both modes.

## 1. Character

An architectural, calm, academic workspace: the 2D app should feel like the same building as the 3D study hall (sage desks, warm concrete, charcoal UI, green active borders).

**Anti-generic rules**
- No purple or violet gradients.
- No neon on black, no glassmorphism blur.
- Not shadcn's default look.
- Flat surfaces with hairline borders.
- One accent (terracotta), used sparingly for "act now" moments.
- Numbers in mono.

## 2. Colour tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#EFF1EC` | `#141815` | Page canvas |
| `--surface-1` | `#FAFBF7` | `#1D221E` | Cards, panels |
| `--surface-2` | `#FFFFFF` | `#242A25` | Raised: popovers, dock, Copilot panel |
| `--surface-sunken` | `#E6E9E2` | `#101311` | Inputs, table stripes, code |
| `--border` | `#D5DBD1` | `#2C342D` | Hairlines (1px) |
| `--border-strong` | `#B9C2B5` | `#3B453C` | Hover, dividers |
| `--text` | `#1F2620` | `#E3E8E0` | Body (≥ 13:1) |
| `--text-2` | `#4A544B` | `#B4BEB2` | Secondary |
| `--text-muted` | `#5C665D` | `#8F9A90` | Captions, meta (≥ 5:1) |
| `--primary` | `#3F6B3B` | `#8CBF7E` | Primary actions, active nav, focus |
| `--primary-hover` | `#335A30` | `#A0CC93` | — |
| `--on-primary` | `#FFFFFF` | `#102010` | Text on primary (6.2 / 8.0) |
| `--primary-soft` | `#E1EBDD` | `#22301F` | Selected rows, chips |
| `--accent` | `#A84E22` | `#E48A5C` | Terracotta: "needs attention", streak flame, CTA highlights |
| `--accent-soft` | `#F4E3D9` | `#3A2418` | Accent chips |
| `--success` | `#2F6B2A` | `#86C77A` | — |
| `--warning` | `#8A5A00` | `#E6B450` | Risk band: Watch |
| `--danger` | `#B3261E` | `#F2867D` | Risk band: High, destructive |
| `--info` | `#2B5F86` | `#8BB8E0` | Neutral info, links |
| `--focus-ring` | `0 0 0 2px var(--bg), 0 0 0 4px var(--primary)` | same | `:focus-visible` only |

Soft backgrounds for semantic chips use the hue at about 12% over the surface. The text on them is the full-strength token.

### Rank colours (gamification)

| Rank | Rating | Light | Dark |
|---|---|---|---|
| Newbie | < 1200 | `#6B6B6B` | `#A8A8A8` |
| Pupil | 1200–1399 | `#2E7D32` | `#7FCB7A` |
| Specialist | 1400–1599 | `#00796B` | `#5CC8B8` |
| Expert | 1600–1899 | `#1F5FBF` | `#7EA8F0` |
| Candidate Master | 1900–2099 | `#7B3FA0` | `#C49AE6` |
| Grandmaster | ≥ 2100 | `#C62828` | `#F08080` |

Rank text is always paired with an icon or label, so colour is never the only signal.

### Data visualisation

- **Categorical (max 6, in order):** sage `--primary`, terracotta `--accent`, `--info`, `#8A7A2E` (light) / `#D2C27A` (dark) olive, `#6B5B95` (light) / `#B3A4D9` (dark) muted plum, `--text-muted`.
- **Sequential (heatmap, 5 steps):**
  - light `#E6E9E2 → #C9DCC2 → #9DC093 → #6A9A60 → #3F6B3B`
  - dark `#1D221E → #2D4429 → #4A6E42 → #6F9A63 → #8CBF7E`
- **Diverging (risk):** `--success` ↔ neutral `--border-strong` ↔ `--danger`.
- **Gridlines:** `--border`. Axis text: `--text-muted` at 12px. Run every new chart colour through the contrast check before use.

## 3. Typography

| Role | Font | Size / line height | Weight |
|---|---|---|---|
| Display (landing only) | Manrope | 44 / 52 | 700 |
| H1 | Manrope | 28 / 36 | 700 |
| H2 | Manrope | 22 / 30 | 600 |
| H3 | Manrope | 18 / 26 | 600 |
| Body | Manrope | 15 / 24 | 400 |
| Small / meta | Manrope | 13 / 20 | 500 |
| Label (uppercase off) | Manrope | 12 / 16 | 600, +0.02em tracking |
| Numbers, scores, ranks, code | JetBrains Mono | inherit | 500, tabular figures |

- Load both fonts with `next/font` (self-hosted at build time, no runtime Google requests).
- Sentence case everywhere. Never use all-caps headings.

## 4. Space, shape, elevation, motion

- **Spacing scale (4pt):** 4, 8, 12, 16, 20, 24, 32, 40, 56.
- **Radius:** 14px cards and panels · 10px controls · 999px pills (HUD, chips) · 18px floating dock.
- **Elevation:** flat by default (border only). Shadows only on floating elements (dock, popovers, Copilot): `0 8px 24px rgb(15 20 15 / 0.10)` in light; in dark, a border plus `0 8px 24px rgb(0 0 0 / 0.45)`.
- **Motion:** 120 ms hover, 200 ms panels, 320 ms page; `cubic-bezier(0.2, 0.8, 0.2, 1)`. Respect `prefers-reduced-motion` (no movement, keep fades). No looping decorative animation.

## 5. Layout

- **App shell:**
  - left rail, 240px (64px collapsed), on `--surface-1`
  - top bar, 56px, holding page title, global search, theme toggle, rank pill and streak
  - content max-width 1280px with 24px gutters
  - Copilot panel, 380px, slides over from the right
- **Grid:** 12 columns; stat tiles 3-up or 4-up; at most 2 chart cards per row.
- **Density:** comfortable by default. Faculty tables use a compact 40px row height.

## 6. Components (spec, not code)

- **Buttons:**
  - Primary: `--primary` fill, `--on-primary` text.
  - Secondary: `--surface-1` with a `--border` ring.
  - Ghost: hover `--primary-soft`.
  - Destructive: `--danger`.
  - One primary per view.
- **Stat tile:** label (12px, muted) above the value (28px mono), with an optional delta chip (success or danger soft).
- **Risk card:** band chip (OK, Watch or High), predicted score in mono, the top 3 factors as plain sentences, and an "Explain" link to the Copilot.
- **Rank pill:** rank colour dot, rank name, rating in mono. Clicking it opens the leaderboard.
- **Streak:** flame icon in `--accent` plus a day count. The heatmap uses the sequential ramp with a 3px cell gap and 2px radius.
- **Skill-gap matrix:** rows are skills, columns are have / need / gap. Gap cells use a warning or danger soft fill.
- **Marks grid:** spreadsheet feel, sticky header, live percentage column, validation message inline under the cell.
- **Copilot panel:**
  - header with a context chip ("Viewing: Resume")
  - message list: user messages right-aligned on `--primary-soft`; assistant messages left-aligned on `--surface-1`, text only, no avatar clutter
  - quick-action chips
  - `degraded` badge when the answer came from a fallback
- **Reliability panel:** one row per provider: status dot, model, p50 latency (mono), cooldown timer, chaos switch (admin).
- **Empty states:** headline plus one line plus one action. No illustrations needed.
- **Toasts:** bottom-centre, auto-dismiss after 4 s. Errors are human-readable ("Couldn't reach the AI service, using a backup"), never raw.

## 7. 3D campus palette (P2)

| Element | Light-scene value | Notes |
|---|---|---|
| Floor | `#CFCBC4` concrete, roughness 0.9 | Subtle tile lines `#BDB8B0` |
| Walls | `#F2F1EC`, roughness 0.85 | — |
| Study tables | `#B9C79E` sage, roughness 0.6 | Matches the reference |
| Chairs | `#3E4A5C` slate, roughness 0.7 | — |
| Pod markers / zone lines | `--primary` emissive 0.15 | Pods numbered 01–05 |
| Accent objects | `--accent` | Whiteboard frames, signage |
| Skylight frame | `#E9E7E1` | — |
| Lighting | Directional 2.2 at warm 5600K + hemisphere sky `#EAF2FF` / ground `#CFCBC4` 0.6 | Soft shadows, ContactShadows 0.35 |

The HUD uses the app tokens on `--surface-2` at 92% opacity (no blur), with pill radius 999px and a 1px `--border`.

## 8. Accessibility checklist

- AA contrast verified for every token pair above. Re-check any new pair.
- Visible `:focus-visible` ring on every interactive element; full keyboard path through every pillar.
- Charts have text summaries; risk and rank never rely on colour alone.
- Forms: labels always visible, errors tied to fields via `aria-describedby`.
- Light and dark screenshots of every main screen for the docs (Playwright, `prefers-color-scheme` emulation).
