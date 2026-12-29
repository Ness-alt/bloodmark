# Bloodmark — Design System

**Mode:** Operate (a local Markdown editor). This system is about precision and restraint; the brand shows up in the small details.

## World
- **Appearance:** true-dark, Minimal's neutral greys with a crimson accent for active states only. **Dark-only on purpose**; light mode is out of scope.
- **Type:** OpenMono for everything you read and every control: one monospace grid, so the rendered view and the edit view line up. Headings stand out by size and weight, not colour.
- **Wordmark:** "Bloodmark" is set in **Astloch Bold** (`app/assets/Astloch-Bold.ttf`, SIL OFL 1.1, an AGENTS.md exception). It is the only other face: the top bar and the splash.

## One theme
Bloodmark has a single theme: `app/palette.blood` (`Pal`) plus the type constants in `app/theme.blood`; `make_styles(v)` is the only consumer. There is no theme switch, no `--theme` flag and no crossfade (all removed 2026-12-23, D11).

Type scale from Minimal by Steph Ango (kepano/obsidian-minimal, MIT). Only values are taken, no code. The colours are Bloodmark's own.

| Role | Note | Face |
|---|---|---|
| Note body, tables, code, frontmatter, editor line fields | 16px | OpenMono Regular (table header SemiBold) |
| H1 / H2 / H3 / H4 / H5 / H6 | 18 / 16.8 / 16 / 14.4 / 13.6 / 13.6 px | SemiBold (Minimal 600 and 500), H6 Regular (400); all in tx1 |
| Top-bar path | 14px (prefix 13) | OpenMono |
| Chrome (sidebar rows, fields, top bar, buttons, status, captions) | 13px / captions and status 12px | OpenMono |
| Wordmark | Astloch Bold 23px | the only other face |

Inline styles: `**strong**` is Bold, `*emphasis*` is SemiBold (OpenMono has no italic), `~~struck~~` is muted, code sits on ui1. Note rows are 1.55 times their font size tall (`row_h`) in both the reading view and the editor; frontmatter and tables keep the face's own height. Reading column: 40rem = 640px.

## The colour rule
`ui.Color` floats are **linear** sRGB (`pkg/ui/gpu/abi.blood:5`), so never build a colour from `byte/255` floats. Every colour comes from `app/palette.blood` as sRGB bytes and goes through `Rgb.c()`, which calls `ui.Color.srgb`.

## Palette (sRGB), Bloodmark dark (the colours are Bloodmark's own)

| Role | Value | Use |
|---|---|---|
| bg1 | `#121214` | Note canvas, splash |
| bg2 | `#0d0d0f` | Top bar, sidebar, status bar |
| bg3 | `#161619` | Search field, list panel, code blocks, frontmatter |
| ui2 | `#1e1e22` | Raised: button hover |
| sel | `#1e1e23` | Selected row |
| hover | `#18181c` | Hovered / open row |
| ui1 | `#222227` | Hairlines, borders, table header, inline code |
| ui3 | `#2c2c32` | Button border |
| tx1 | `#e4e4e7` | Body, file names, splash text |
| tx2, tx4 | `#8b8b94` | Muted and soft text |
| tx3 | `#5a5a62` | Faint, decoration only: quote bar. Never text |
| h1 | `#e8735a` | H1 |
| h2 | `#d9a46a` | H2, H3 |
| h4 | `#c4955f` | H4-H6 |
| link | `#d9a46a` | Links to notes |
| accent | `#d6335a` | Bloodmark crimson, **active states only:** selected-row bar, active-block accent, unsaved dot |
| warn | `#f07178` | Links to missing notes, and errors |

Text contrast is at least 4.5:1 on every surface it sits on (tx1 on all five surfaces, tx2 on bg1/bg2, tx4 on bg1/bg2/bg3/ui1, warn on bg1/bg2). The lowest is tx4 on bg3 at 4.53:1; the accent is a graphic and is at least 3:1 on bg1/bg2 (3.2). Tests enforce all of it.

## Type scale
See "One theme". Chrome rows keep 13px OpenMono (advance 7.8px), captions and status 12px (7.2px/char).

## Spacing and shape
- **Fixed heights:** top bar 38px, status bar 26px.
- **Widths:** sidebar 260px. The reading column has a maximum width of 640px (40rem) with 32px side padding. The minimum window size is 760×480.
- **Alignment:** the title/path and the body share one left edge: x=293 with the sidebar open, x=224 with it hidden. Window-button clearance is 78px. The wordmark is left-aligned beside the window buttons: its left edge is at 78 + 14 = 92px (`wordmark_x()`), vertically centred in the 38px bar, and with the sidebar hidden. Only the wordmark moves; the path/title stay on the body column.
- **Radii:** 0 everywhere (buttons, list panel, code, frontmatter, result rows). The one exception is the sidebar filter / search field, a full pill (radius 15 on a 30px row).
- **Gaps:** 8px between blocks, 6px between buttons.

## Components
- **Splash:** on launch without `--open` no note is open and the main pane shows "Bloodmark" (Astloch Bold 92px, tx1) over "Markdown notes, written in blood" (OpenMono Regular 18px, tx1) with an 8px gap, centred both ways in the pane by Fill spacers (so also with the sidebar hidden). The sidebar cursor starts on `welcome.md` (highlighted, not opened). The top-bar path is empty; the status bar shows Problems and the hints, with no load, blocks or words (load appears after the first open). Opening any note (click, Down/Up landing, Return, `--open`) replaces it; there is no way back to it.
- **Top bar:** a single row containing the wordmark, the inline path (muted folders, then the bright file name, then the crimson unsaved dot), and five icon buttons (Toggle sidebar, New note, Save, Undo, Redo) pinned 16px from the right edge. Each is a 28x24 square-cornered, borderless row (hover bg ui2, a11y name via describe) holding a 16px canvas glyph: 1.5px round strokes in tx2 (sidebar panel, plus in a square, arrow into a tray, curved arrows back and forward). 4px gaps; `tb_w()` is 172. No tooltips (D13).
- **Sidebar filter:** a canvas magnifier (14px, muted, 1.5px round strokes) plus a borderless 28px field on bg1, inside a 30px `search` pill row (radius 15). There is no placeholder text; the accessible name is "Filter notes". Clicking the icon focuses the field.
- **Vault search (⌘⇧F):** replaces the sidebar tree with the filter-style search row (name "Search vault"), then hits grouped under a semibold note name; each hit is a muted `L<line>` plus a clipped snippet, or a muted "No matches". Esc or ⌘⇧F returns to the tree.
- **Problems (⌘⇧P):** a status-bar button "Problems (N)" toggles a sidebar panel in place of the tree: a muted "Problems (N)" header, then issues grouped under a note name; each row is the kind plus a muted `L<line>`, with a clipped muted detail underneath, or a muted "No problems". Click opens the note at the issue through the unsaved-changes guard. N is the last computed count (lazy, see D8).
- **Sidebar tree:** rows sit directly on the list surface with no boxes. Folders show ▸/▾. The cursor row, folder or note, gets the bg3 surface plus a 2px crimson bar (`ui.SELECTED` on that row; folders keep `EXPANDED`). When the cursor is on a folder, the open note's row keeps a subtler mark: the ui1 surface, semibold, no bar. Long names are shortened with a middle ellipsis.
- **Sidebar keys (Finder outline view):** Up/Down move the cursor over every visible row, folders included, with no wrap. Landing on a note opens it through the unsaved-changes guard (Cancel puts the cursor back on the open note); landing on a folder only selects it. Right expands a collapsed folder, or steps to the first child of an expanded one; Left collapses an expanded folder, or climbs to the parent; ⌥Right/⌥Left expand/collapse the whole subtree; Return toggles a folder, or opens the note under the cursor (on the splash this opens `welcome.md`). Left/Right/Return are not bound while a text field has focus, and no tree key is bound in search or Problems mode. With a filter active the folders are forced open, so Left climbs instead of collapsing.
- **Links:** wikilinks and Markdown links are part of the sentence, SemiBold in the link colour, and turn tx1 on hover. A missing target is warn red (accessible name "… (missing)"); an external link is muted and does nothing. Clicking a link opens the note; clicking anywhere else in the line edits it. See D28.
- **Active block:** edited in place, not in a panel. The block's rendered lines are swapped for stock single-line fields with no fill, border, padding, accent bar or button, so nothing moves on activation. A source line is shown as one field per visual row, wrapped with the reading view's own `wrap_text` and column budget (paragraph, quote and list text after the marker, headings at their own advance), so a long line wraps instead of scrolling sideways and the rows sit on the rendered lines (within 1px; the marker prefix shift of D17 stays). Rows after the first of a list item or quote are indented to the rendered text origin. Break spaces stay at the end of the row before the break; the source line is exactly the concatenation of its rows. Typing flows text to the next row, Backspace/Delete/arrows cross a wrap like ordinary text, Return splits the source line (continuing a list or quote prefix, D24; Shift+Return never adds one). Colour and font come from the field's `FieldSpec.style` (heading level, quote, code, frontmatter, body). Leading and trailing blank lines of the block are held aside and re-attached byte-exact on commit. Frontmatter wraps like text, in both views; code and raw blocks do not wrap. Links show as source while editing. See D18.
- **Save prompts:** a warn-bordered strip above the note: one plain sentence, then buttons in a row, 8px apart. Unsaved changes: Save / Discard / Cancel. Changed on disk: Overwrite / Reload / Cancel, with Reload left out when the file is deleted or unreadable. Only one strip shows at a time; the changed-on-disk one wins.
- **Linked mentions:** below the note, after a hairline: "Linked mentions (N)" in muted text, then one row per mention showing the source note name in body colour and an ellipsized muted snippet. Clicking a row opens the note through the unsaved-changes guard. Hidden when N is 0.
- **Status bar:** the load time, block count and transient status on the left; shortcut hints and frame time / FPS (or `idle`) on the right.

## Known limits (pkg/ui 0.0.20)
- Editing: the editor uses stock single-line fields, one per visual row (D18), with the app owning the wrap, the caret mapping across rows and the row-crossing keys.
- No inline styled text: styled rows are built from fixed-width runs (D28), which needs a monospace face. Table cells are not styled.
- No native text truncation, so `ellipsize()` exists.
- No control over the window-button inset.
- Edit mode shows list source prefixes, so text shifts right when a block is mounted: task +23.8px, bullet +2.6px. Tasks were +41.0px before the `[ ]` marker change (D17); a negative field pad has no effect in `ui`.
