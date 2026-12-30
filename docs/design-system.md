# PlayVision — Design System Specification

**Document Version:** 1.0  
**Status:** Draft for Review (`docs/planning` branch)  
**Design Direction:** **Arena Dark** (default) with full **Light Mode** support  
**Aligned With:** [requirements.md](requirements.md), [mvp-scope.md](mvp-scope.md), [user-flow.md](user-flow.md), [ui-wireframes.md](ui-wireframes.md)

> **Documentation only:** No UI code, CSS tokens, or font packages have been implemented yet.  
> **Reference note:** Any approved high-fidelity mockups provided later serve as visual reference only; all numbers, player names, and statistics shown in mockups are **demonstration data only**, not verified AI outputs.

---

## 1. Brand Identity & Theme Philosophy

PlayVision carries an original, premium **basketball analytics** identity inspired by modern arenas and film-room workflows: high-contrast, focused, uncluttered, and data-first.

- **Default theme:** **Arena Dark** (`data-theme="dark"`), ideal for extended video review and film-room analysis.
- **Full Light Mode:** Complete token parity (`data-theme="light"`) for bright gyms, offices, and printable/report-adjacent review.
- **User-controlled persistent preference:** Coaches can toggle between **Dark** and **Light** mode from the topbar or Settings. Persist the choice in `localStorage` (e.g., `playvision-theme`) and apply it before initial paint to prevent flash of unstyled content.

---

## 2. Color Tokens

### 2.1 Core Theme Palettes

| Semantic Token | CSS Variable | Arena Dark (Default) | Light Mode | Usage |
|---|---|---|---|---|
| Background | `--color-bg` | `#101318` | `#F1F3F6` | App canvas / page background |
| Surface | `--color-surface` | `#202630` | `#FFFFFF` | Cards, panels, modals, sidebar, topbar |
| Surface Elevated | `--color-surface-elevated` | `#272F3C` | `#F8FAFC` | Hover states, dropdowns, active rows, table headers |
| Primary Accent | `--color-accent` | `#FF7629` | `#C2410C` | Primary actions, active indicators, key highlights |
| Primary Accent Hover | `--color-accent-hover` | `#FF8C4D` | `#9A3412` | Hover state for primary buttons/links |
| Accent Text (on Accent) | `--color-accent-contrast` | `#101318` | `#FFFFFF` | Text/icons placed inside solid accent buttons |
| Primary Text | `--color-text` | `#F4F5F7` | `#182230` | Headings, body copy, table values |
| Secondary Text | `--color-text-muted` | `#B0B8C5` | `#475569` | Labels, metadata, timestamps, helper text |
| Border | `--color-border` | `#343C48` | `#DCE1E8` | Dividers, card outlines, input borders |
| Focus Ring | `--color-focus` | `#FF7629` | `#C2410C` | Visible keyboard focus outline (`2px` + offset) |

### 2.2 Semantic Status Tokens

Status indicators always pair **color + icon + text label** (never color alone).

| Status | Dark Mode (Text / Subtle Bg) | Light Mode (Text / Subtle Bg) | Typical Use |
|---|---|---|---|
| **Success / Completed / Connected** | `#4ADE80` / `rgba(74, 222, 128, 0.14)` | `#15803D` / `#DCFCE7` | Job completed, API healthy, track reviewed |
| **Warning / Processing / Approximate** | `#FACC15` / `rgba(250, 204, 21, 0.14)` | `#A16207` / `#FEF9C3` | Processing, unreviewed track, approx. heatmap notice |
| **Error / Failed / Disconnected** | `#F87171` / `rgba(248, 113, 113, 0.14)` | `#B91C1C` / `#FEE2E2` | Failed job, upload rejected, API unreachable |
| **Info / Queued** | `#60A5FA` / `rgba(96, 165, 250, 0.14)` | `#1D4ED8` / `#DBEAFE` | Job queued, informational banner, M2 notice |

---

## 3. Page-Specific Design Directions

Every page shares the exact same color tokens, typography, radii, and component grammar across Dark and Light modes, while adapting layout density to the task:

| Page Area | Approved Direction | Layout & Identity Guidance |
|---|---|---|
| **Dashboard** | **Courtside Command Center** | Crisp KPI strip, recent matches, live/active processing job cards, API health status, and direct quick actions. High scannability with balanced breathing room. |
| **Login & Registration** | **Modern Sports Editorial** | Clean split or centered editorial framing with strong `Space Grotesk` headline hierarchy, concise basketball value statement, minimal form card, and clear validation states. |
| **Video Analysis Workspace** | **AI Film Room** | Desktop-first dark-friendly canvas prioritizing the MP4 video pane (`~65%` width), compact playback/overlay controls, synchronized event timeline bar, and tabbed side panels (`Review`, `Events`, `Analytics`). |
| **Performance Analytics** | **Tactical Analytics** | Structured analytical grid combining movement trails, **approximate heatmap** viewport (with explicit uncalibrated notice), filter toolbar, and tabular/chart breakdowns with non-color-only series differentiation. |
| **Teams, Players, Reports & Settings** | **Minimal Professional** | Calm, utilitarian layouts focused on clean tables, straightforward forms, generous whitespace, predictable CRUD modals/drawers, and clear export/privacy controls. |

### 3.1 Approved Design Reference Mockups

The four approved high-fidelity reference mockups are stored in `docs/design-references/`. They serve as **visual references only**; all displayed names, numbers, charts, and statistics are **demonstration data only**, not verified AI outputs.

| Reference Mockup | Relative Link | Design Direction |
|---|---|---|
| Coach Login (Editorial) | [coach-login.png](design-references/coach-login.png) | Modern Sports Editorial |
| Coach Dashboard (Dark) | [dashboard-dark.png](design-references/dashboard-dark.png) | Courtside Command Center — Arena Dark |
| Coach Dashboard (Light) | [dashboard-light.png](design-references/dashboard-light.png) | Courtside Command Center — Light Mode |
| AI Film Room (Analysis) | [ai-film-room.png](design-references/ai-film-room.png) | AI Film Room |

![Coach Login Reference](design-references/coach-login.png)
![Dashboard Dark Reference](design-references/dashboard-dark.png)
![Dashboard Light Reference](design-references/dashboard-light.png)
![AI Film Room Reference](design-references/ai-film-room.png)

---

## 4. Typography

### 4.1 Font Families
- **Headings / Display:** `'Space Grotesk', system-ui, -apple-system, 'Segoe UI', sans-serif`
- **Interface / Body:** `'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif`
- **Numeric / Timestamps / IDs:** `ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace` (or `font-variant-numeric: tabular-nums` inside `Inter` for aligned table columns and KPIs).

### 4.2 Type Scale

| Token | Size | Line Height | Weight | Font | Usage |
|---|---|---|---|---|---|
| `display` | `2.25rem` (36px) | `1.15` | `700` | Space Grotesk | Editorial auth title / hero |
| `h1` | `1.75rem` (28px) | `1.2` | `700` | Space Grotesk | Page titles |
| `h2` | `1.25rem` (20px) | `1.3` | `600` | Space Grotesk | Section headers, modal titles |
| `h3` | `1.0rem` (16px) | `1.4` | `600` | Space Grotesk | Card headers, panel titles |
| `body` | `0.9375rem` (15px) | `1.5` | `400` | Inter | Primary prose and descriptions |
| `body-sm` | `0.875rem` (14px) | `1.45` | `400` / `500` | Inter | Tables, forms, list items, buttons |
| `caption` | `0.75rem` (12px) | `1.35` | `500` | Inter | Eyebrows, badges, timestamps, table headers |

---

## 5. Spacing, Layout Grids & Border Radii

### 5.1 Spacing Scale (4px Base Unit)
`4px` (`1`) · `8px` (`2`) · `12px` (`3`) · `16px` (`4`) · `20px` (`5`) · `24px` (`6`) · `32px` (`8`) · `48px` (`12`) · `64px` (`16`)

### 5.2 Layout Grids & Breakpoints
- **Wide Desktop (`>= 1280px`):** Fixed sidebar (`240px`) + fluid main content; Video Analysis Workspace uses `~65%` video / `~35%` side panel.
- **Desktop / Laptop (`1024px – 1279px`):** Sidebar (`220px`), 2–4 column KPI/card grids, comfortable horizontal table scroll when needed.
- **Tablet / Small Viewport (`< 1024px`):** Sidebar collapses to a drawer triggered from the topbar; multi-column grids stack to 1–2 columns; Video Analysis Workspace stacks video player above tabbed side panels.
- **Max Content Width:** Management pages cap around `1280px` for comfortable reading; **AI Film Room** uses full viewport width to maximize video space.

### 5.3 Border Radii
- **Inputs, buttons, compact controls:** `8px`
- **Cards, tables, panels, modals:** `12px`
- **Video viewport & chart containers:** `12px`
- **Pills, status badges, theme toggle thumb:** `999px`

---

## 6. Core UI Components

### 6.1 Buttons
- **Primary:** Solid `--color-accent` fill with `--color-accent-contrast` text (`#101318` on `#FF7629` in dark mode; `#FFFFFF` on `#C2410C` in light mode). Minimum height `38px` (`44px` on auth primary actions).
- **Secondary:** `--color-surface-elevated` fill with `1px solid --color-border` and `--color-text`.
- **Ghost / Icon:** Transparent background; hover reveals `--color-surface-elevated`. Used for toolbar controls and table actions.
- **Danger:** Subtle error surface + error text/border; used for irreversible actions (delete video/team/account) behind confirmation modals.
- **States:** Clear hover, active, keyboard focus ring (`2px solid --color-focus`, `2px` offset), and disabled (`opacity: 0.55`, `cursor: not-allowed`).

### 6.2 Forms & Inputs
- Single-column default layout with visible labels positioned above inputs (never placeholder-only).
- `1px solid --color-border`, `--color-surface` background (or slightly recessed dark field `#161B22` in dark mode for clear depth), `8px` radius.
- Focus replaces border with `--color-focus` plus outer focus ring.
- Inline error messages displayed beneath invalid fields with error icon and clear corrective text (e.g., duplicate jersey number warning, non-MP4 upload rejection).

### 6.3 Cards & Tables
- **Cards:** `--color-surface` fill, `1px solid --color-border`, `12px` radius, `20px–24px` padding (`16px` in compact film-room panels). Avoid heavy drop shadows in dark mode; rely on tonal surface contrast and crisp borders.
- **Tables:** Subtle uppercase/caption header row (`--color-surface-elevated`), row dividers (`1px solid --color-border`), hover highlight, right-aligned tabular numerals, and explicit empty/loading skeleton rows.

### 6.4 Navigation & Theme Toggle
- Left sidebar houses milestone-1 sections (`Dashboard`, `Teams`, `Matches`, `Video Library`, `Reports`), a subtle divider for gated **Live Analysis (M2)**, and bottom-anchored `Settings` + `Log Out`.
- Active navigation item uses an accent left indicator bar + elevated surface + bold label (not color alone).
- Topbar displays breadcrumb/page context, backend health pill, user indicator, and an accessible **Light / Dark theme toggle** button with `aria-label` and icon (`Sun` / `Moon`).

### 6.5 Charts & Approximate Heatmaps
- **Color-blind-safe series differentiation:** Never distinguish players or event series by color alone. Combine distinct hues with:
  - Different **line dash styles** (solid, dashed, dotted)
  - Distinct **point marker shapes** (circle, square, triangle, diamond)
  - **Direct labels**, player jersey numbers, and interactive tooltips on hover/focus.
- **Approximate Heatmaps:** Use a perceptually clear sequential gradient (e.g., transparent → muted amber → accent orange `#FF7629` in dark mode; pale tint → `#C2410C` in light mode) with a **persistent legend and badge**: *"Approximate — uncalibrated camera view"*.
- **Demo data notice:** Any illustrative charts shown in mockups or docs represent demonstration data only.

### 6.6 Video Playback Controls (AI Film Room)
- Clean control bar directly beneath the video viewport: Play/Pause, step back/forward (e.g., `±5s` or frame step), tabular timestamp (`04:12 / 24:10`), playback speed selector (`0.5×`, `1×`, `1.5×`, `2×`), volume/mute, fullscreen, and **Overlay toggle** (`Tracks On/Off`, `Trails On/Off`).
- Synchronized timeline scrubber beneath controls displays subtle markers for coach-tagged basketball events; clicking a marker seeks immediately to that event's timestamp.
- Keyboard shortcuts (when focus is outside text inputs): `Space` (play/pause), `ArrowLeft` / `ArrowRight` (seek).

### 6.7 Status Indicators & Progress Bars
- Compact pill badges combining **icon + concise text** (`Queued`, `Processing 54%`, `Completed`, `Failed`, `Reviewed`, `Unreviewed`, `Connected`, `Disconnected`).
- Job progress bars use `6px–8px` rounded tracks (`--color-border` background, `--color-accent` fill) paired with percentage and current stage text.

---

## 7. Accessibility Requirements

- **Contrast targets:** Target WCAG **AA** (`>= 4.5:1` for normal text, `>= 3:1` for large text and essential UI boundaries) across **both** Arena Dark and Light modes.
  - Use `#101318` dark text on `#FF7629` accent buttons in dark mode (stronger readability than white on bright orange).
  - Use `#FFFFFF` white text on `#C2410C` accent buttons in light mode.
- **Keyboard navigation:** All buttons, forms, tabs, modals, timeline markers, and theme toggles must be operable via keyboard with visible `:focus-visible` outlines.
- **Non-color cues:** Status badges, validation errors, active nav items, and chart series must always include text, icons, shapes, or patterns in addition to color.
- **Semantic markup:** Use proper landmarks (`<nav>`, `<main>`, `<header>`), `<label>` bindings, `aria-live="polite"` on dynamic status/job updates, and descriptive `alt`/`aria-label` attributes on icon-only controls.
- **Reduced motion:** Honor `prefers-reduced-motion: reduce` by disabling non-essential transitions and pulsing effects.

---

## 8. Functional Animations (Limited & Purposeful)

Animations are subtle, fast (`150ms–220ms`, `ease-out`), and strictly functional:
- Smooth hover/focus transitions on buttons, inputs, and table rows.
- Progress bar width transitions when polling job percentages.
- Brief fade/slide transitions on modals, drawers, and responsive sidebar toggles.
- **Avoid:** Decorative parallax, heavy blur effects, bouncing KPI counters, looping flashy animations, or anything that distracts during basketball film review.
