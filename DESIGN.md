# Bloodmark — Design System

**Mode:** Operate (a local Markdown editor). This system is about precision and restraint; the brand shows up in the small details.

## World
- **Appearance:** true-dark, matching dark-mode OpenCode and Obsidian, with near-black chrome. The app is **dark-only on purpose** (two dark themes, see "Two themes"). The intended use is focused, local, long-form writing in low ambient light. Light mode is out of scope for v0.1.
- **Type:** a monospace reading grid. In Bloodmark the note is one 14px mono face (JuliaMetal); all chrome is OpenMono in both themes. One body size is used for everything in the note, so the rendered view and the edit view share one grid. Headings stand out by **colour and weight, not size**.
- **Wordmark:** "Bloodmark" is set in **Astloch Bold**. The font is bundled at `app/assets/Astloch-Bold.ttf` under SIL OFL 1.1, as the only asset exception in AGENTS.md. It is used for the wordmark only.

## Two themes
A `Theme` (`app/theme.blood`) is a palette (`Pal`) plus a type set (face ids and sizes); `make_styles(v, theme, dim)` is the only consumer. Default is **Bloodmark**; **Cinnabar** is a calm neutral variant. Switch with the top-bar button (labelled with the other theme's name), ⌘⇧T, or start with `--theme cinnabar`. Not persisted (the app may only write `.md` files); every launch starts in Bloodmark.

| Role | Bloodmark | Cinnabar |
|---|---|---|
| Note body | JuliaMetal Regular 14 | Inter Regular 15 |
| Headings H1/H2/H3/H4 | JuliaMetal 18/16/15/14, differ by colour and size (one weight) | Inter Bold 22 / SemiBold 18, 16, 15 |
| Code, tables, frontmatter, editor line fields | JuliaMetal 14 (same grid as the rendered note) | OpenMono 14 (tables header SemiBold) |
| Top-bar path | OpenMono 14 (prefix 13) | OpenMono 14 (prefix 13) |
| UI chrome (sidebar rows, fields, top bar, buttons, chips, mentions, status, captions) | OpenMono 13 / captions and status 12 | OpenMono 13 / captions and status 12 (identical; geometry test-enforced) |
| Wordmark | Astloch Bold 23, "Bloodmark" | Astloch Bold 23, "Cinnabar" |

JuliaMetal readability at 14px: crisp and on-grid, lowercase and digits read well; the fraktur capitals V, W and S are ambiguous (V reads as D: "Dermilion", "Dalue"). Kept as specified, not swapped.

Cinnabar palette (sRGB; every role not listed is a Bloodmark-family neutral):
| Role | Hex | Use |
|---|---|---|
| side | `#111115` | Top bar, sidebar, status bar |
| canvas | `#16161a` | Main pane |
| surf / raised | `#1c1c21` / `#24242a` | Fields, list, code, buttons / table header, hover |
| sel / hover | `#24242b`/`#1e1e24` | Tree rows |
| hair / edge / sline | `#28282f` / `#36363e` / `#26262c` | Dividers, borders |
| body | `#e6e6ea` | Text, **and H1/H2/H4** (headings use weight and size, not colour) |
| muted / faint | `#8e8e98` / `#62626c` | Metadata, quotes / quote bar |
| cinnabar (accent role) | `#e34234` | Active states only: selected-row bar, active block, unsaved dot |
| warn | `#e8b04a` | Missing wikilinks, errors (chip border `#543e1a`) |

The contrast test covers body, muted, h1, h2, h4 and warn on side, canvas, surf, raised, sel and hover in **both** palettes (≥4.5:1), and the accent as a graphic (≥3:1).

**Crossfade:** on toggle, main and sidebar opacity springs to 0 (120ms, `Style.transition = .Curve`), the theme swaps 130ms later, then opacity springs back to 1. Chrome surfaces carry the same transition so their backgrounds ease between palettes. Text colour and size are not animatable in `ui`, so they change at the swap, under the faded content.

## The colour rule
`ui.Color` floats are **linear** sRGB (`pkg/ui/gpu/abi.blood:5`), so never build a colour from `byte/255` floats. Every colour comes from `app/palette.blood` as sRGB bytes and goes through `Rgb.c()`, which calls `ui.Color.srgb`. There is one palette and one conversion path.

## Palette (sRGB), Bloodmark
| Role | Hex | Use |
|---|---|---|
| side | `#0d0d0f` | Top bar, sidebar, status bar |
| canvas | `#121214` | Main document pane |
| surf | `#161619` | Filter field, note list, code, frontmatter, active block, buttons |
| raised | `#1e1e22` | Table header bar, button hover |
| sel / hover | `#1e1e23` / `#18181c` | Selected and hovered tree rows |
| hair / edge | `#222227` / `#2c2c32` | 1px dividers and borders |
| body | `#e4e4e7` | Body text, file names, buttons |
| muted | `#8b8b94` | Metadata, path prefix, quotes, list markers, captions, status bar |
| faint | `#5a5a62` | Quote bar (never used for text) |
| h1 | `#e8735a` | H1, vermilion, bold |
| h2 / h3 | `#d9a46a` | Amber, semibold |
| h4+ | `#c4955f` | Amber, regular |
| crimson | `#d6335a` | **Active states only:** selected-row bar, active-block accent, unsaved dot |
| warn | `#f07178` | Missing wikilinks and errors (chip border `#4a2228`) |

All text meets **4.5:1 contrast or better** on every surface (the lowest is 4.92:1, and a test enforces this). Crimson is never used for text and meets 3:1 for graphics.

## Type scale
| Use | Size / weight |
|---|---|
| Note body, headings, tables, edit fields | 14px; per theme (JuliaMetal in Bloodmark; Inter body/headings and OpenMono code in Cinnabar) |
| Chrome: sidebar rows, buttons, chips | 13px OpenMono (advance 7.8px) |
| Path | 14px OpenMono (prefix 13) |
| Captions | 12px OpenMono (7.2px/char) |
| Status bar | 12px OpenMono |
| Wordmark | Astloch Bold, about 23px |

(Chrome rows are identical in both themes; see "Two themes" for per-theme note type sets. The theme button has a fixed 90px width so "Bloodmark"/"Cinnabar" never move the button group.)

## Spacing and shape
- **Fixed heights:** top bar 38px, status bar 26px.
- **Widths:** sidebar 260px. The body column has a maximum width of 760px with 32px side padding. The minimum window size is 760×480.
- **Alignment:** the title/path and the body share one left edge: x=293 with the sidebar open, x=224 with it hidden. Window-button clearance is 78px. The wordmark is left-aligned beside the window buttons: its left edge is at 78 + 14 = 92px (`wordmark_x()`), vertically centred in the 38px bar, in both themes and with the sidebar hidden. Only the wordmark moves; the path/title stay on the body column.
- **Radii:** 8px for the filter row (the `search` surface), 10px for the note list and chips, 6px for code, frontmatter, the active block and buttons, and 5px for compact buttons.
- **Gaps:** 8px between blocks, 6px between buttons.

## Components
- **Top bar:** a single row containing the wordmark, the inline path (muted folders, then the bright file name, then the crimson unsaved dot), and the Side / New / Save / Undo / Redo buttons pinned 16px from the right edge.
- **Sidebar filter:** a canvas magnifier (14px, muted, 1.5px round strokes) plus a borderless 28px field on the `surf` surface, inside a 30px `search` row (radius 8). There is no placeholder text; the accessible name is "Filter notes". Clicking the icon focuses the field.
- **Vault search (⌘⇧F):** replaces the sidebar tree with the filter-style search row (name "Search vault"), then hits grouped under a semibold note name; each hit is a muted `L<line>` plus a clipped snippet, or a muted "No matches". Esc or ⌘⇧F returns to the tree.
- **Problems (⌘⇧P):** a status-bar button "Problems (N)" toggles a sidebar panel in place of the tree: a muted "Problems (N)" header, then issues grouped under a note name; each row is the kind plus a muted `L<line>`, with a clipped muted detail underneath, or a muted "No problems". Click opens the note at the issue through the unsaved-changes guard. N is the last computed count (lazy, see D8).
- **Sidebar tree:** rows sit directly on the list surface with no boxes. Folders show ▸/▾. The cursor row, folder or note, gets the `sel` surface plus a 2px crimson bar (`ui.SELECTED` on that row; folders keep `EXPANDED`). When the cursor is on a folder, the open note's row keeps a subtler mark: the `hover` surface, semibold, no bar. Long names are shortened with a middle ellipsis.
- **Sidebar keys (Finder outline view):** Up/Down move the cursor over every visible row, folders included, with no wrap. Landing on a note opens it through the unsaved-changes guard (Cancel puts the cursor back on the open note); landing on a folder only selects it. Right expands a collapsed folder, or steps to the first child of an expanded one; Left collapses an expanded folder, or climbs to the parent; ⌥Right/⌥Left expand/collapse the whole subtree; Return toggles a folder. Left/Right/Return are not bound while a text field has focus, and no tree key is bound in search or Problems mode. With a filter active the folders are forced open, so Left climbs instead of collapsing.
- **Wikilink chips:** existing targets show ↗ and the label; missing targets show the label and "(missing)" in warn red. Both appear below their line, because `ui` has no inline styled text runs.
- **Active block:** a `surf` panel with an `edge` border and a 2px crimson left accent. It holds one single-line field per source line, a **Split line** button, and a muted hint caption.
- **Linked mentions:** below the note, after a hairline: "Linked mentions (N)" in muted text, then one row per mention showing the source note name in body colour and an ellipsized muted snippet. Clicking a row opens the note through the unsaved-changes guard. Hidden when N is 0.
- **Status bar:** the load time, block count and transient status on the left; shortcut hints and frame time / FPS (or `idle`) on the right.

## Known limits (pkg/ui 0.0.19)
- No multi-line text input, so the editor uses one field per line.
- No inline styled text runs, so wikilinks are chips.
- No native text truncation, so `ellipsize()` exists.
- No control over the window-button inset.