# Synaps design system (from Nexus), for Optic

This is how Synaps Nexus looks and behaves, written down so Optic can match it. Every value here is taken from Nexus's
production styles. `layout.html` in this folder is a working page built only from these rules: start from it.

**The test for any screen:** would a busy executive understand it in ten seconds, and trust it enough to act?

---

## 1. Principles

1. **Calm, not loud.** Black, white, and grays. No brand colors, no gradients, no decoration. Color is reserved for one
   thing: an error that needs fixing. Everything else is said with weight, size, position, and words.
2. **The answer first.** Each screen opens with what changed and what to do about it, then the detail. A page starts with a
   title and one sentence explaining it, then the most important numbers, then the list or table behind them.
3. **Every number can be explained.** A figure should open to the records it came from. Never show a number you can't trace.
4. **One primary action per view.** Exactly one black button where a decision is made. Everything else is secondary
   (gray) or a text link.
5. **Plain words.** Write for a CFO, not an engineer. "Bills waiting for approval", not "Pending AP items (n)".
6. **Quiet structure.** Separate things with space and a single hairline, not boxes inside boxes. Cards are flat gray tiles,
   not shadows.
7. **Respect attention.** No badges that don't need action, no counts that are zero, no animation that isn't feedback.

## 2. Brand

- **Wordmark:** `Synaps Optic`. Geist, weight 600, 17px, letter-spacing -0.01em, a 0.28em gap between the two words.
  **Both words are fully dark (`--fg-1`)**: never gray out or color the product name.
- **Mark:** the 24px line icon sits 10px to the left of the wordmark, stroke `--fg-1`, 2px, round caps. The starter page
  uses the shared Synaps mark; replace it if Optic gets its own.
- **Favicon:** the mark alone, as SVG.

## 3. Tokens

Copy these exactly; build everything from them. Never write a raw color in a component.

```css
:root{
  --font-sans:'Geist',ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif;
  --font-mono:'Geist Mono',ui-monospace,SFMono-Regular,Menlo,monospace;

  --surface-page:#ffffff;    /* the page */
  --surface-card:#f5f5f5;    /* tiles, chips, selected nav, secondary buttons */
  --surface-raised:#ffffff;  /* cards on gray, inputs, dialogs, drawers */

  --fg-1:#0d0d0d;            /* text, primary buttons, icons, the wordmark */
  --fg-2:#5d5d5d;            /* secondary text, labels, descriptions */
  --fg-3:#6b6b6b;            /* small meta: tags, counts, chart labels (see note) */

  --border-subtle:#ededed;   /* layout lines: header, sidebar, card edges */
  --border-default:#e5e5e5;  /* list and table row lines, inputs */

  --btn-primary-bg:#0d0d0d; --btn-primary-hover:#2b2b2b; --btn-primary-fg:#ffffff;
  --btn-secondary-bg:#f5f5f5; --btn-secondary-hover:#ebebeb; --btn-secondary-fg:#0d0d0d;
  --fill-strong:#0d0d0d; --on-fill:#ffffff; --track:#e5e5e5;

  --scale-1:#d4d4d4; --scale-2:#8a8a8a; --scale-3:#5d5d5d; --scale-4:#0d0d0d;  /* ordered data: aging, intensity */
  --danger:#b42318;          /* errors only */

  --shadow-float:0 20px 60px rgba(13,13,13,.11);   /* dialogs, drawers, menus: things above the page */
  --scrim:rgba(13,13,13,.32);
  --ease:cubic-bezier(.2,0,0,1);
}
```

**Contrast note.** The Synaps design system's original `--fg-3` was #8a8a8a, which fails WCAG AA for small text (3.4:1).
Nexus uses #6b6b6b (5.3:1). Use #6b6b6b. #8a8a8a survives only as `--scale-2`, a chart fill, never as text.

**Dark mode** isn't designed yet. Don't improvise one; Nexus sets `color-scheme: light`.

## 4. Type

One family, Geist, at three weights: 400, 500 (headings, labels, buttons, emphasis), 600 (the wordmark only).
Geist Mono 400 for code, IDs, and raw records.

| Role | Size / line height | Weight | Extra |
|---|---|---|---|
| Page title (h1) | 36 / 1.1 (30 on phones) | 500 | letter-spacing -0.02em |
| Page intro | 15 / 1.65 | 400 | `--fg-2`, max 520px wide |
| Big number (metric) | 32 / 1.1 | 500 | -0.02em, tabular |
| Drawer value | 36 / 1.1 | 500 | -0.02em, tabular |
| Section title | 18 / 1.35 | 500 | -0.01em |
| Card title | 16 / 1.4 | 500 | |
| Body, row title | 14 / 1.4 to 1.55 | 500 for titles, 400 for body | |
| Table cell | 13 / 1.5 | 400 | |
| Description, caption | 12.5 / 1.6 | 400 | `--fg-2` |
| Label, table header | 12 / 1.4 | 400 (500 for form labels) | `--fg-2` |
| Kicker, chip | 11 / 1.4 | 400 | kicker in `--fg-2` |
| Tag | 10 / 1.2 | 400 | `--fg-3` |

Rules:
- **Sentence case everywhere**: titles, buttons, menu items, column headers. Never ALL CAPS, never Title Case.
- **Numbers:** `font-variant-numeric: tabular-nums`, right-aligned in tables, never wrapped.
- Base font size is 14px. Body text never goes below 12px; 10 to 11px is only for tags, kickers, and chips.

## 5. Space, shape, and motion

- **Spacing steps:** 4, 6, 8, 12, 16, 20, 24, 28, 40, 56, 64. Use the larger steps between sections, the smaller inside.
  - Page padding 56px top, 40px sides (32 and 20 on phones), 100px bottom.
  - Page header to content: 40px.
  - Between major sections: 64px, with a hairline and 40px above the next title (`.band`).
  - Card padding 20 to 24px. Rows 16 to 18px tall padding.
- **Radius:** 999px for everything you press (buttons, chips, filters, segmented controls, nav items, toasts). 16px for cards,
  tiles, dialogs. 10px for inputs and items inside a tile. Nothing square except tables.
- **Lines:** 1px. `--border-subtle` for structure, `--border-default` between rows.
- **Shadows:** only on things that float above the page (`--shadow-float`). Cards on the page have none.
- **Motion:** 120ms `--ease` for hover and press; 160 to 360ms for things that enter or resize. Buttons scale to 0.98 when
  pressed. Nothing loops or bounces. `prefers-reduced-motion` turns every transition and animation off.

## 6. Layout

```
┌──────────────────────────────────────────────────────────────┐
│ Top bar, 56px: mark + wordmark ............ secondary + primary │
├──────────┬───────────────────────────────────────────────────┤
│ Sidebar  │  Page (max 1040px, centered)                       │
│ 220px    │   Title + one-sentence intro (two columns)         │
│ nav      │   Metrics (auto-fit tiles, min 200px)              │
│ groups   │   Card or list of what needs attention             │
│          │   ── band ──                                       │
│ footer   │   Table or detail                                  │
└──────────┴───────────────────────────────────────────────────┘
```

- **Top bar** sticks, white, hairline below. Right side: at most one secondary and one primary button.
- **Sidebar** sticks below the top bar. Pill-shaped items, 36px tall, 13px/500 in `--fg-2`. The current page gets
  `aria-current="page"`, a gray pill, and `--fg-1` text. Group labels are 11px/500 `--fg-3`. Counts sit on the right in 11px
  `--fg-3`, and only when there's something to act on.
- **Main** column is at most 1040px wide, centered.
- **At 860px and below:** the sidebar becomes a horizontal, scrollable strip under the top bar, its footer hides, page
  padding shrinks to 32/20, and multi-column rows stack.
- Grids use `repeat(auto-fit, minmax(min(100%, Npx), 1fr))`, so they reflow without breakpoints.

## 7. Components

Class names match Nexus, so engineers can move between the two codebases. `layout.html` has a working example of each.

| Component | Class | Rules |
|---|---|---|
| Primary button | `.btn.btn-primary` | 40px tall (36 with `.btn-sm`), pill, 14px/500. One per decision. |
| Secondary button | `.btn.btn-secondary` | Gray pill. For "Cancel", "Export", "Open". |
| Text link | `.tlink` | 12px/500 `--fg-1`, hover to `--fg-2`. For row actions: "See evidence", "Open". |
| Page header | `.vh` | h1 left, one-sentence intro right, aligned to the bottom; stacks when narrow. |
| Metric tile | `.metric` | Gray tile, 136px minimum. Label (12px `--fg-2`), value (32px), note (12.5px `--fg-2`). |
| Direction | `.xm-up`, `.xm-down` | An arrow after the value in `--fg-2`. Never green or red: up isn't always good. |
| Needs attention | `.xm-alert` | A 3px black bar on the tile's left edge. Use sparingly. |
| No data | `.xm-none` | Value in `--fg-3`, with a note saying what's missing and how to add it. |
| Card | `.fcard` | White, 16px radius, subtle border. Head (kicker + title + action), then rows. |
| Card row | `.move` | Title (14/500), body (12.5 `--fg-2`), actions on the right. Hairline between rows. |
| List row | `.listrow` | Plain rows between hairlines, for lists without a card. |
| Table | `table` in `.tbl-wrap` | No vertical lines, no zebra stripes, no fills. 12px gray headers, 13px cells, 18px row padding. Numbers right-aligned. Two-line cells: `.cell-title` and `.cell-sub`. Row actions are text links in `.cell-actions`. Scrolls sideways on small screens instead of squeezing: the wrapper needs `position: relative` (or screen-reader-only labels inside escape it and widen the page) and `tabindex="0"` with an `aria-label`, so keyboard users can scroll it. Same for `.chart-scroll`. |
| Chip | `.chip` | Gray pill, 11px. Status or category: "Approved", "Due Friday". |
| Tag | `.tag` | 10px `--fg-3`, for small meta next to a title. |
| Filters | `.filters` > `.filter` | Gray pills with a count; selected is black with `aria-pressed="true"`. |
| Segmented control | `.seg` | Two to four options, such as a period. Selected is black. |
| Field | `.field` > `.field-label` + `.input` | 40px inputs, 10px radius, border darkens to `--fg-1` on focus. Hint text in `--fg-2` inside the label. |
| Dialog | `.modal` | 580px (880 with `.modal-wide`), 28px padding, footer buttons on the right: secondary, then primary. Over a `.scrim`. |
| Drawer | `.drawer` | Slides in from the right, up to 680px. For explaining a number: kicker, title, big value, then sections of evidence. |
| Toast | `.toast` | Black pill at the bottom center, 44px. Confirms what happened and offers "Undo". |
| Empty state | `.empty` | Say what will appear here and the one action that makes it appear. Never "No data". |
| Progress | `.progress` | A 3px bar, black on `--track`, with a label row above. |
| Error text | `.err-text` | `--danger`, only next to the thing that's wrong, with what to do. |

## 8. Showing data

- **Lead with the change, not the level.** "Margin fell 2.1 points to 31.4%, mostly Gearbox material cost" beats a chart.
- **Format numbers for reading:** $1.2M, $48K, $950; 31.4%; 2.1 pts. Exact values go in the drawer and in exports.
- **Dates:** "Oct 14", "Oct 2026", "Q3 2026". Relative times ("2 hours ago") only for activity.
- **Negatives:** a minus sign, `-$48K`, never red and never parentheses on screen (exports may use accounting style).
- **Charts** sit in a gray tile (`.chart-tile`):
  - Lines are 2px `--fill-strong` with round joins. A comparison or baseline is a 1.5px dashed `--fg-3` line.
  - Gridlines are horizontal only, in `--border-default`. Labels are 11px `--fg-3`.
  - A legend sits above the chart, never inside it.
  - No 3D, no pies, no more than two series in one chart.
  - Ordered categories (age buckets, severity) use `--scale-1` to `--scale-4`, light to dark.
  - Wide charts scroll sideways with a 600px minimum.
- **Status is a word, not a color:** "Late", "Approved", "Needs review", in a chip.

## 9. Writing

- Say what happened and what to do: "3 bills are over their purchase order. Review them before Friday's payment run."
- Buttons are verbs that name the result: "Approve 3 bills", "Send reminder", "Download CSV". Never "Submit" or "OK".
- Errors say what went wrong and how to fix it, without blame: "This file has no date column. Add one, or choose which column
  holds the date."
- Confirmations say what changed: "Approved 3 bills. Undo".
- No exclamation marks, no "Oops", no jargon, no internal names. Spell out abbreviations the first time.
- Numbers in text use digits: "3 bills", not "three bills".

## 10. Accessibility (required, not optional)

- WCAG 2.1 AA: text contrast 4.5:1 or more (every token above passes for its intended use).
- Every interactive element works with a keyboard and shows a 2px `--fg-1` focus ring (`:focus-visible`, 2px offset).
- Dialogs and drawers trap focus, close with Escape, and return focus to what opened them.
- Pressed and current states use `aria-pressed` and `aria-current`, not only a visual style.
- Icons that carry meaning have a text label. Decorative ones get `aria-hidden="true"`.
- Charts have a text summary next to them, and the same data is reachable as a table.
- Touch targets are at least 32px tall, 40px for primary actions.
- Respect `env(safe-area-inset-*)` on phones, and test at 390px width: nothing may scroll sideways except tables and charts.

## 11. Before a screen ships

- [ ] It opens with a title, one sentence, and the most important numbers.
- [ ] There's at most one black button in view, and it names its result.
- [ ] No raw colors in the CSS: only tokens. No color carries meaning except errors.
- [ ] Every number is formatted for reading and can be opened to its source.
- [ ] Empty, loading, and error states are written, not left blank.
- [ ] It works at 390px, 860px, and 1440px, with no sideways page scroll.
- [ ] It works by keyboard alone, and an automated accessibility check (axe) passes.
- [ ] The text is in sentence case and plain words.
