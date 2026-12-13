# Design system: Campus editorial

The source of truth for `frontend/styles/tokens.css` and `frontend/styles/globals.css`.
The look of a university magazine: warm paper, fountain-pen ink and a serif for headings, with hand-drawn line art of the campus.
Every text and background pair below meets WCAG 2.1 AA (4.5:1 or better) on the page, card and input surfaces in both themes.

## Principles

- **Paper and ink.** Warm paper surfaces, ink-blue text and actions. One warm accent (marigold) for "act now" moments: overdue fees, holidays, the motto.
- **Type carries the character.** Newsreader (serif, optical sizes) for page titles, card titles and big numbers; Manrope for everything else. Figures use tabular numerals, not a code font.
- **Structure is information.** Rules and borders separate content that differs (the front page's three columns, a course header); repeated content of the same kind uses cards.
- **One illustration per screen at most.** The campus drawing on the home page, the crest in the header. No decorative gradients, glass effects or emoji icons.
- **Motion only answers an action**: opening the study chat, a toast, a typing indicator. Reduced-motion preferences are respected.

## Colour tokens

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#F3EEE4` | `#1A1C21` | Page (light adds a faint paper grain) |
| `--surface-1` | `#FBF8F2` | `#212429` | Cards, panels, sidebar |
| `--surface-2` | `#FFFDF8` | `#272A30` | Raised: modals, menus, study chat |
| `--surface-sunken` | `#EAE3D5` | `#15171B` | Inputs, tabs track |
| `--border` / `--border-strong` | `#DDD4C3` / `#C3B8A2` | `#33363D` / `#464A52` | Hairlines, hover |
| `--rule` | `#2B2F36` | `#ECE6DA` | Heavy rules under page headings |
| `--text` | `#22252B` | `#ECE6DA` | Body (12:1 or better) |
| `--text-2` | `#4A4D54` | `#C2BCB0` | Secondary text |
| `--text-muted` | `#616368` | `#9A958B` | Captions, meta |
| `--primary` | `#2E4A7D` | `#A3B9E2` | Ink blue: links, buttons, focus, active nav |
| `--accent` | `#8A5A12` | `#E2AD52` | Marigold: overdue, holidays, streaks |
| `--success` / `--warning` / `--danger` | `#3F6B3A` / `#8A5A00` / `#A63D32` | `#94C487` / `#E2AD52` / `#EE8E80` | Status chips and meters |

## Type

| Role | Face | Size / line height | Weight |
|---|---|---|---|
| Hero title (public site) | Newsreader | clamp(38–62 px) / 1.02 | 500 |
| Page title | Newsreader | 36 / 42 | 560 |
| Section and card titles | Newsreader | 26 / 32, 19 / 26, 18 / 24 | 560–600 |
| Big numbers (stats, scores) | Newsreader, lining tabular figures | 34 / 38 | 560 |
| Body | Manrope | 15 / 24 | 400–500 |
| Labels and captions | Manrope | 13 / 18 | 600 |
| Reading view (course notes) | Newsreader | 18 / 30, max 70 characters a line | 400 |

## Shape and space

- Radius: cards 10 px, controls 8 px, chips and pills fully round.
- Spacing on a 4 px grid; page padding 24 px; content width up to 1280 px (study mode uses the full width).
- Shadows only on floating layers (modals, menus, the Copilot button).

## Components worth knowing

- **Course header:** serif title over a heavy rule, with the main action on the right.
- **Stat card:** label, big serif number, one-line hint; the whole card is a link when it leads somewhere.
- **Study chat:** a docked side panel with a draggable left edge (320–900 px, remembered per browser), a conversation menu, source chips and follow-up suggestions.
- **Chips:** status (ok, watch, risk, info), outline for neutral tags, primary for selected filters.
