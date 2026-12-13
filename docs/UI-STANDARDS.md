# OpenReader UI & Interaction Standards

> **Status:** v1.3.0 refinement baseline. Platform-independent rules for the
> desktop app and the planned browser-based OpenReader Web.
> **Canonical tokens:** `pdfreader_lib/ui_theme.py`.
> **Dialogs:** `pdfreader_lib/dialogs.py`.

## 1. First principles

1. **The document is the interface.** The PDF page is the authoritative visual
   layer. OpenReader adds interaction, never a second copy of the document's
   content.
2. **Reading is the default.** Opening, scrolling, selecting text, copying and
   navigating require no mode switch.
3. **Enhance, do not repaint.** Inactive form fields show the PDF's own
   appearance. OpenReader only draws editors, focus rings, outlines and chrome.
4. **Local and quiet.** No cloud, accounts, telemetry or decorative noise.
5. **One obvious action.** Prefer the smallest number of clicks and the safest
   default action.

## 2. Interaction priority

Highest to lowest inside the document area:

1. Modal dialog — owns all input.
2. External file drop — local PDF URLs only; skipped while a modal dialog is
   active or outside the main window.
3. Active placement tool (Add Text / Sign / Image) — page click places; Escape
   exits.
4. Edit-object overlay under the cursor — select, move, resize, double-click text
   to edit.
5. Form field under the cursor — focus, edit, toggle.
6. Page text selection — drag, double-click, Ctrl+C, right-click Copy.
7. Scrolling, scrollbar, page controls and keyboard navigation.

Internal edit-object dragging uses mouse events, not a drag-and-drop payload, so
it never collides with external drop routing.

## 3. Design tokens

Tokens are semantic, not literal. Components must ask for a role, never a raw
color.

| Role | Light | Dark | Use |
|---|---|---|---|
| `accent` | `#ff255f` | `#ff4d7a` | Primary actions, focus, selection identity |
| `surface` | `#ffffff` | `#222327` | Cards, dialogs, raised areas |
| `app_bg` | `#f3f3f5` | `#1a1b1e` | Application chrome |
| `text` | `#1b1b1f` | `#ececed` | Body copy |
| `text_muted` | `#7a7b82` | `#9b9ca4` | Secondary metadata |
| `border` | `#dfe0e4` | `#34353b` | Dividers and control borders |
| `error` / `error_ink` | `#b3261e` / `#8c1d18` | `#f2b8b5` / `#ffb4ab` | Errors, destructive actions |
| `warning` / `warning_ink` | `#8a5a00` / `#6b4600` | `#ffd180` / `#ffdfa6` | Advisory warnings, required-empty |
| `success` / `success_ink` | `#1e7b45` / `#17663a` | `#7ddc9a` / `#a8efbd` | Completion, saved states |
| `info` / `info_ink` | `#1f5fa8` / `#184a82` | `#9ccaff` / `#bcd8ff` | Neutral information |

Rules:
- Color is never the only carrier. Pair it with an icon, label or shape.
- Destructive buttons are outlined (`transparent` background, `error_ink` text),
  not filled bright red.
- Warning and error dialogs use a neutral surface; only the icon and action
  accents carry the semantic color.
- Text on a surface must meet WCAG AA (4.5:1). `contrast_ratio()` in
  `ui_theme.py` is the check used by the test suite.
- The application theme never changes the PDF page or the focused field's paper
  color. Those come from the document.

## 4. Typography, spacing and shape

- UI font: Segoe UI on Windows, system UI font elsewhere; fall back to a
  platform sans-serif stack on the web.
- Sizes: 11 px metadata, 12 px controls, 13 px body, 15–18 px headings.
- Spacing scale: 4, 8, 12, 16, 24 px. Prefer multiples of 4.
- Radii: 2 px for in-page controls, 4 px for buttons/inputs, 6–8 px for dialogs
  and cards.
- Toolbar/icon size: 16–18 px logical, 1.4–1.6 px stroke, 2× render for HiDPI.
- Focus ring: 1 px accent border plus a subtle 1–2 px offset; never a heavy fill.

## 5. Form fields

| State | Document layer | Overlay |
|---|---|---|
| Inactive | Native widget appearance visible | Transparent; text invisible |
| Focused | Native value covered | Opaque paper color sampled from the page; PDF font/size/color/alignment; 1 px accent ring |
| Read-only | Native appearance visible | No editor; dashed muted outline |
| Required-empty / invalid | Native appearance visible | Amber outline; advisory status |

- Sample the paper color from the rendered page; never assume white.
- Typography comes from the widget (`text_font`, `text_fontsize`, `text_color`,
  `/Q`, `/MaxLen`, password/multiline flags). Fall back to Helvetica when the
  embedded family is unavailable.
- Checkboxes/radios: hide the Qt indicator, keep a transparent hit target, use
  the PDF's native indicator, and re-render the page after a change.
- A field with no appearance stream shows a readable fallback value/indicator.
- Validation is advisory; never block typing.

## 6. Text selection

- Applies to every page in single and continuous modes.
- Drag selects; double-click selects a word; Ctrl+C and the context-menu Copy
  action copy; Select All selects the page.
- Cross-page drags select from the start point to the end page and join lines
  with newlines.
- Selection is stored in PDF coordinates and repainted at the current zoom, so
  scrolling, zooming and tab switches preserve it.
- Annotation actions apply to single-page selections; cross-page selections
  explain that limitation instead of failing silently.

## 7. Dialogs and status

- Message kinds: `info`, `success`, `warning`, `error`.
- Safe action is the default; destructive actions are outlined and explicitly
  labeled.
- Warning bodies use normal text, not large saturated backgrounds.
- Do not display raw exception internals. Log the detail and show a public
  message.
- Status messages are short, specific and disappear when the action is done.

## 8. Chrome and tabs

- The context formatting toolbar is hidden until an edit object is selected or
  inline text editing is active.
- Toolbar and tab controls have hover, focus, checked and disabled states.
- The empty workspace is quiet: one title, one sentence, one primary action.
- Form Navigator statuses use semantic tokens and text, not color alone.

### Tabs

Tabs are responsive and calm; they never turn into unreadable slivers.

- Width adapts to the window, tab count and filename length. When all full names
  fit, each tab gets its full text width; a short filename is never stretched
  across the bar.
- The active tab keeps its full filename wherever physically possible. Inactive
  tabs shrink progressively toward a readable minimum (88 px in the desktop app).
- Filenames that exceed the available width are elided, with the full filename
  and path available in the tooltip.
- When even the minimum widths cannot fit, the bar overflows into scroll buttons
  instead of compressing tabs into unusable sizes.
- Recompute on window resize, tab open/close, filename changes and active-tab
  changes. Width changes are immediate; no animation is used, so reduced-motion
  preferences are respected by default.
- Closing a tab is immediate unless an unsaved-document confirmation is needed.
  Select the adjacent in-memory tab, never reopen a document from disk, preserve
  other tabs' undo/authentication/unsaved state, and release the closed
  document's resources.
- A dirty document keeps its `●` indicator and accessible tab name. Close buttons
  remain stable, keyboard reachable and labelled with the document name.
- The final tab closes to the clean empty workspace.

## 9. Accessibility

- Every interactive control has an accessible name and a visible focus state.
- Tab order follows reading order; Shift+Tab reverses it.
- Keyboard: Ctrl+O, Ctrl+S, Ctrl+Shift+S, Ctrl+W, Ctrl+T, Ctrl+C, Ctrl+Z/redo,
  Tab/Shift+Tab in forms, Escape to leave a tool.
- Icons are paired with tooltips/accessible names; color is not the only signal.

## 10. Web mapping

For OpenReader Web, expose the same tokens as CSS custom properties:

```css
:root {
  --or-accent: #ff255f;
  --or-surface: #ffffff;
  --or-app-bg: #f3f3f5;
  --or-text: #1b1b1f;
  --or-border: #dfe0e4;
  --or-error-ink: #8c1d18;
  --or-warning-ink: #6b4600;
  --or-success-ink: #17663a;
  --or-info-ink: #184a82;
  --or-focus: #ff255f;
}
[data-theme="dark"] {
  --or-accent: #ff4d7a;
  --or-surface: #222327;
  --or-app-bg: #1a1b1e;
  --or-text: #ececed;
  --or-border: #34353b;
  --or-error-ink: #ffb4ab;
  --or-warning-ink: #ffdfa6;
  --or-success-ink: #a8efbd;
  --or-info-ink: #bcd8ff;
}
```

Keep the document layer separate from chrome in the web implementation too:
the PDF canvas is authoritative; the form/selection layers are overlays.

## 11. Non-goals

- A general-purpose component framework.
- Animation as a primary feedback mechanism.
- Redesigning the v1.2.8 toolbar or brand lockup.
- Theme-specific coloring of the PDF page.
