# Bloodmark — Architecture & Decisions Log

## D1 — Project Name
- **Working name:** Bloodmark (candidate release name: Cinnabar)
- **Scope:** Local-only Markdown editor strictly sandboxed to `./sandbox_notes/`.

## D2 — Pre-Flight Toolchain & Capability Summary (verified 2026-12-22)
- **Blood:** 0.0.20 (#9858feae) since 2026-12-23; was 0.0.19 (#54f5e63e) at `~/.blood/bin/blood`. It is not on a non-login shell PATH, so call it by absolute path. Source reference: `<blood-src>`.
- **GPU prerequisites:** Xcode CLT and clang are present. The `ui` macOS host uses **Metal/AppKit** (`pkg/ui/package.blood`: `mac/*.m`). **MoltenVK and wgpu-native are not needed on macOS**; they are Linux-only. The earlier "missing" finding is withdrawn.
- **Scaffold decision:**
  - Repo root gets `workspace.blood` with `members: ["core", "app"]`.
  - Create `core` with `blood new core --lib`. It depends on `md`, with `verify` as a test dependency.
  - Create `app` with `blood new app`. It depends on `core` and `ui`.
  - Built-in deps need `source: .Blood` plus `blood pkg lock`.
- **`md`:**
  - It provides HTML/ANSI output and a streaming event parser with byte spans that map back to the source.
  - It handles GFM tables and task lists.
  - Entities are decoded: `&#x27;` becomes `'` and `&copy;` becomes `©`; `&amp;` is kept.
  - **No wikilink support**, so `core/` must parse `[[target|alias]]` and `[[target#heading]]` itself.
- **Atomic save:** `std.sys.Fs.write_atomic(path, bytes)`. Tests use `provide { std.sys.MemFs }` (verified). Fault tests use `std.sim.SimFs` with `SimFsFaults`.
- **`std.Tape`:** a property-testing draw tape, not an undo structure. Undo/redo in `core/` is our own type.
- **`verify`:** `verify.property` works (verified). `verify.spec`/`Model` exist (per the docs) for the undo/redo model check.

## D3 — Phase 2 UI Gate (Kill-Switch Record)
- **Verdict: GO.**
  - Scratch probe: the `checklist.blood` example in a fresh external package. `blood pkg lock`, then `blood check` gave `ok`, and `blood build` produced a Mach-O arm64 binary (1.35 MB).
  - The user separately confirmed that `blood run ui.checklist.main` renders natively.
- **FFI policy (APPROVED by user 2026-12-22, narrow):** recorded in AGENTS.md. Original note: the app's `package.blood` must depend on the built-in `ui` with `allow_ffi: true` so that the `ui` native host can link. Our code declares no `ffi` field, no C, no `extern` and no `std.Unsafe`. `core/` has no FFI at all.
- **Entry gotcha:** `main` must use `provide { ui.WindowHost } { ui.run(...) }`. `needs { ui.WindowHost }` on `main` is rejected.
- **Editor:** a multiline `v.editor` exists over `ui.SharedDocument`, with built-in history. It is single-font plain text.
- **Live preview (user decision 2026-12-22):** the primary target is **block-swapping inline preview**. Inactive `BlockSpan`s render as read-only styled `ui` widgets, built from `md.parse_events` and its byte spans. Only the focused block mounts `v.editor` with raw Markdown. Split-pane is a fallback only, used only if mounting or focusing `v.editor` inline inside a scroll list hits a real `ui` limitation. `core/` is identical either way.

## D4 — Pre-Alpha Workarounds & Known Limitations
- `dbg(e)` returns its value, so a bare `dbg(...)` statement is rejected as a type mismatch. Bind it.
- Use `std.bytes.of_str` (returns `Vec<u8>`). `std.text.of_str` does not exist.
- A `ui` State holding a `SharedDocument` cannot be `@derive(Copy)` like the checklist example's State. Expect ownership friction in `app/`.
- Never run `blood lint --fix` on `ui` code.
## Track B — vault naming (Phase 0)
- Root smoke notes use spec names: `welcome.md`, `formatting.md`, `utf8_entities.md` (wikilink alias/heading/missing-target cases live in welcome.md + formatting.md).
- Trader slugs (canonical; not in spec, chosen by worldbuilder, already linked from minerals): vane_and_sons_assay, hoyt_streak_house, carmine_hand_factor, salt_road_factors, brannoc_weigh, guild_clerk_tesser, guild_warden_ashby, widow_oquinn, sable_runner, kiln_quarter_broker.
- Planned lore notes linked ahead of time: vermilion_reach, assay_standards, streak_plate_law, guild_seals, obsidian_accord.
- Links: relative Markdown links for paths; `[[basename|alias]]` wikilinks for cross-refs.

## D5 — Phase 1 core engine (2026-12-22)
- **Spans:** `compute_spans` derives top-level block starts from `md.parse_events` (`Batch.sources[i].start`, with container depth tracked via Quote/EndQuote, Item.First/EndList), snapped back to a line start. Each span runs to the next start, so blank lines/gaps belong to the preceding block and leading blanks to the first. No events (empty/whitespace) => one `Other` span; there is always >= 1 block.
- **Spans while active:** edits keep spans stable (only the active span grows/shrinks, later spans shift). Spans are re-derived by `deactivate_block`, merge and undo/redo. `move_next/prev` deactivate (re-parse) first, so a block split by an edit yields its pieces as separate blocks.
- **Undo/redo:** own splice stack (`Edit { pos, removed, inserted }`), unbounded (no cap yet). Undo/redo set `dirty = true` (no comparison against the saved snapshot). A new edit clears redo.
- **merge_with_prev_block:** collapses the previous block's trailing line breaks/blank lines to one line break (CRLF if the gap used CRLF). No-op (false) if already exactly one break (e.g. heading followed by paragraph).
- **Entities (literal):** the buffer and spans keep `&amp;`, `&#x27;`, `&copy;` byte-for-byte; nothing in `core/` decodes them. `md` decodes only in rendered output (`&#x27;` -> `'`, `&copy;` -> `©`, `&amp;` stays `&amp;`). Test 8 covers it.
- **Wikilinks:** own parser (`find_wikilinks`): single-line, no nested brackets, needs a target or heading; does not skip code spans (callers pass prose blocks).
- **Paths:** `path_error` also rejects any `:` (drive-like), control bytes, `.` segments, and requires lowercase `.md` with a non-empty stem. Vault layer additionally resolves every existing prefix and refuses (`Escape`) any that resolves outside `sandbox_notes/`; list skips symlinks.
- **verify.spec: WORKS on 0.0.19** at the first attempt. `verify.spec<NoteModel, NoteState, NoteAct>(..).try_explore(.{ name })` returned `Proof.Proved`; a mutant (SaveFail clearing dirty) is caught (test fails). Caveat: it checks an abstract model of (active, count, dirty, undo), not `Note` itself; the real code is covered by the property tests.

## D4 additions — Phase 1 findings
- `let x: str = s[a..b]` still holds a live view of `s`; reassigning the owner is rejected (`live_view`). Bind `let v: view str = ..` then `.to_owned()`.
- `catch { MyEnum { .. } => .. }` is refused (`unsupported_pattern`) for enum errors. Use `let r = try f(); r.err() is .Some(.Variant)` or name the variant.
- SimFs fault service is `std.sim.Disk.faults(SimFsFaults{..})` under `provide { std.sim.SimDisk, std.sys.SimFs }` (`std.sim.SimDisk.faults` is rejected as a stored closure). After seeding, `space: 8` reliably fails `write_atomic` with ENOSPC and leaves the old file intact; `eio_at` was not needed.
- Closures given to `md.parse_events` may mutate captured `let`s and push to captured `Vec`s.
- MemFs supports relative paths, `std.sys.Fs.symlink`, and `resolve` follows links, so symlink-escape tests run without disk.
- Property tests: redo stack pending at the end must be drained before snapshotting a "final" state.

## D5 addendum — Gate 1 fixes (2026-12-22)
- **Symlink guard:** `guard()` now walks each path prefix with `std.sys.Fs.lstat` (does not follow links; MemFs reports `Symlink` correctly). Missing prefix => stop; symlink prefix (dangling or not) must `resolve` inside the root, else `Escape`. A dangling link even to an in-vault target is refused. `vault_create` treats any lstat-visible entry (including a dangling link) as `Exists`, after the guard.
- **Source offsets (item 5):** `md.Batch.sources[i].start` ARE original-input byte offsets (CRLF, BOM, tab-indented code, leading blank lines all verified; `source_span` is only needed for normalized `text` spans, which core does not use). Tests G1.5. First span always starts at 0; other starts are snapped back to a line start.
- **Spans:** `BlockSpan` gained `body_end` (content end: trailing \n, \r, spaces, tabs stripped; separator = `[body_end, end)`) and `level: u8` (heading level, 0 otherwise). `edit_active_block`/`edit_active_body` keep them current.
- **merge_with_prev_block:** gap = `[prev.body_end, cur.start)` (whitespace-only lines count as blank). One line break in the gap => whole gap removed (true line join); two or more => collapse to one line break (CRLF if used).
- **Undo cap:** 1000 entries, oldest dropped (`push_undo`). **Per-keystroke undo coalescing is Phase 2's job** (each `edit_active_*` call is one entry).
- **Vault paths are relative to the process CWD** (`sandbox_notes/...`): the app must be launched from the repo root. Phase 2 will handle this.
- **vault_list depth:** recursion stops below 8 nested levels (root + 8); deeper folders are silently skipped.
- **verify.spec model:** now tracks `prev_dirty` + `last_fail` per transition (invariants: SaveFail never clears dirty, never changes it); Deactivate may grow/shrink count (re-parse) with active re-clamped; the test also explores a `bug: true` mutant and asserts `Proof.Violated`.

## D3 addendum — Phase 2 spike result (2026-12-22)
- **Verdict: INLINE and SPLIT_PANE (raw `v.editor`) are both BLOCKED.** `v.editor` mounts inside `v.scroll` and takes focus (headless: `Input.Focus` sets `eph.focus`), but typing never reaches the `SharedDocument`. Proof: `app/spike_tests.blood` (negative marker; flips when ui gains multi-line input).
- Missing primitive: `ui.run`/`ui.app.run` have no input path for multi-line editors. Under `<blood-src>/pkg/ui`:
  - `slab/field.blood:415-418` `focused_single_field` accepts only `.SingleLine`; `field_commit` (:828) uses it, so committed text is dropped for editors.
  - `slab/field.blood:849` (`place_field_focus`) and `:924` (`place_field_hit`) return early for non-`SingleLine`: no caret placement or click-to-caret.
  - `view.blood:2247-2248` `take_field_change` emits changes only for `SingleLine`; `editor.blood:84-112` gives `v.editor` no send/change callback.
  - The only write path is `Scene.edit_document` (`editor.blood:182`), which needs the `Scene`; `ui.run` keeps it private (`window/run.blood:264`), so `on()` cannot reach it.
- A hand-written `poll_window`/`RouteDriver` loop could drive `edit_document`, but it means writing caret, selection and key handling from scratch. Rejected as out of scope.
- Package notes: `blood build`/`run` of `app` works with `allow_ffi` on the built-in `ui` dep only.

## D6 — Phase 2 app (2026-12-22)
- **Chosen path:** (1) read-only viewer first (shipped), (2) block editor built from one single-line `text_field` per source line, only if `View.on_key` bindings fire inside a focused field (see "Step 2" below).
- **Files:** `app/render.blood` (md.parse_events -> display lines, wikilink split/resolve), `state.blood` (State/Msg/update, all vault I/O, guard), `view.blood` (draw), `main.blood`. Parsing, spans, paths, undo, saves stay in `core/`.
- **Entry:** `provide { ui.WindowHost, std.sys.SystemFs } { ui.run(.., inline closure calling update) }`; the inline closure is how `update` (needs `std.sys.Fs`) is called from `on`.
- **Launch (verified):** from the repo root, `blood run app` (6 s timed run: stayed up, no trap, killed by timeout). `blood build app.main -o <out>` also works; run the binary from the repo root. `sandbox_notes/` resolves against the CWD; if missing the app shows an error screen.
- **Rendering:** headings sized by level, mono code panel, quote with accent bar, bullets (all list kinds use a dot), tables/raw as mono plain text, no HTML. Inline emphasis is stripped to plain text (ui has no inline rich-text runs within one `v.text`).
- **Wikilinks:** ui cannot style a run inside a paragraph, so `[[x|y]]` is replaced by its label in the text and each link is shown as a chip under the line (accent for existing, red "(missing)" otherwise). Matching: basename or vault path, case-insensitive, `.md` and `#heading` ignored. Clicking an existing link goes through `Msg.Open`, i.e. the unsaved-changes guard.
- **New Note:** name validated exactly as typed with `core.path_error` (no auto `.md`); error shown inline; file starts as `# <stem>`.
- **Guard:** Save / Discard / Cancel for Open and New. Save failure keeps the prompt and the dirty note. Discard clears `dirty` (edits are dropped only by explicit choice).
- **giant_ledger.md (headless, repo-root CWD):** 7,500 blocks, 10,625 display lines. Open + whole-note render cache 176 ms (one-time); first frame, windowed to 150 blocks (+150 per "Load more blocks"), 5 ms, about 772 nodes. Not virtualized with `v.list`; the window is enough.
- **Test cwd gotcha:** `blood test` from `app/` has a different CWD; the perf test only measures when run from the repo root.

### D6 — Step 2: line-field block editor (shipped)
- **Proof (`app/onkey_tests.blood`):** in a focused `v.text_field`, `v.on_key` bindings for Enter, Backspace, Up and Escape fire, and typed text reaches `on()` as a `FieldChange` (`TextField.selection.caret` gives the column).
- **Catch:** a bound key REPLACES the field's default handling (Backspace fired but did not delete). So Backspace is bound only while that line's selection is collapsed at column 0 (and the line is not the first); elsewhere the field's own Backspace runs. Enter, Up, Down and Esc are bound on every line. Arrow Left/Right, Delete, Home and End are untouched.
- **Model:** click a rendered block -> `Msg.Activate(block)` -> `Note.activate_block`; `block_body` is split into lines (original EOL, LF or CRLF, remembered) and each line mounts a monospace `text_field` (`root/main/doc/e<j>`) in place of the block's rendered lines. Enter splits at the caret, Backspace at col 0 joins, Up/Down move focus (`Cmds.focus`, driven from the `on` closure via `State.want`), Esc or clicking another block commits.
- **Coalescing:** typing only touches the fields. `State.commit_edit` makes ONE `Note.edit_active_body` call (one core undo step), then `deactivate_block`. It runs on Esc, block switch, Save, Undo/Redo and the guard's Save. An unchanged block makes no core call, so activate then Esc is zero-diff and not dirty. Block index after a commit is re-resolved by byte offset, since the commit can split or merge blocks.
- **Dirty:** `State.dirty` = core dirty OR editor text != the block body it opened with, so the marker appears at the first keystroke.
- **Guard:** uses `State.dirty`, so uncommitted editor text is protected. Discard drops the editor, Cancel keeps it.
- **Split of update:** `update_pure` (no `needs`) handles editor, filter and window messages; `update` adds vault I/O. Tests drive `update_pure` through `Scene.input_with`, because ui rejects a `needs` closure passed into `input_with`/`dispatch_with` (`block_expand`).
- **ui limitations hit:**
  - Single-line fields only: a pasted newline becomes a space (`slab/field.blood` `field_single_line`), so multi-line paste is not split into lines.
  - A line cannot contain a newline; there is no soft-wrap editing, and long lines scroll inside their field.
  - Up/Down stop at the first/last line; they do not cross into the neighbouring block.
  - No Cmd+Z/Cmd+Shift+Z app shortcut while a block is mounted (each field keeps its own undo); the Undo and Redo buttons commit the editor first and then call core.
  - Mid-line caret placement by click works (single-line fields); selection across lines does not exist.
- **Wikilink click navigation:** works through `Msg.Open` and the guard (headless-tested); not exercised in a real window by this agent.

### D6 — Gate 2 fixes (2026-12-22)
- **Discard (data loss):** `GuardDiscard` no longer writes `note.dirty`. It resets the editor, calls `note.deactivate_block()`, then runs the pending action. If that fails (NotFound, Exists, Io) the current note is reloaded from disk with `vault_load(cur)`, a true discard (clean, equals disk). If the reload also fails the in-memory note is kept and stays dirty. Tests: three Discard tests in `editor_tests.blood` (failing Open, failing reload, failing New).
- **Quit with unsaved changes (hook EXISTS, wired):** `ui.run`/`ui.app.run` swallow `EV_QUIT` (`window/core.blood:730`, no message), but `ui.app.Runner` offers `Shell.on_close` (`app/sinks.blood:182`), which keeps the window open and delivers a message instead of closing (`app/spec.blood:41-54`, `ClosePolicy` doc). `app/main.blood` now carries a copy of the `ui.app.run` turn loop (`app/runner.blood:2764-2820`, only public `Runner` methods) plus `r.sh.on_close(Msg.CloseReq)`. `CloseReq` goes through the Save / Discard / Cancel guard via `Pend.Quit`; Save or Discard then calls `Cmds.quit`. Cost: the `ui.app` dep (`allow_ffi`, covered by the AGENTS FFI exception) and a duplicated loop that must track upstream changes.
  - **Unverified at runtime:** the guard logic is headless-tested, but the host's close/Cmd+Q path was not exercised in a real window by this agent. `spec.blood:58` and `sinks.blood:207-210` say macOS Cmd+Q and `windowWillClose:` both emit `EV_QUIT`, so both should reach `Shell.on_close`. Include window close and Cmd+Q with unsaved edits in the manual smoke test.
- **Mixed line endings:** `State.eols` stores the terminator after each line; `edit_text` joins with them. Enter gives both halves the EOL of the source line (the last line borrows the previous one, else the first EOL seen, else LF); Backspace-join keeps the later line's EOL. Tested with a block mixing LF and CRLF.
- **Thin-app boundary:** `core.vault_present()` (+ core test) replaces the direct `std.sys.Fs.exists`; `app/` non-test code no longer calls `std.sys.Fs.*`.
- **Test hygiene:** removed two vacuous asserts (operator precedence, `||` focus); the Enter test now asserts exact lines and `eph.focus == line_id(1)`.
- **Known behaviours (v0.2 follow-ups):**
  - Wikilink basename collisions resolve to the first match in sorted vault order.
  - "Load more blocks" pages 150 blocks at a time. `giant_ledger.md` (7,500 blocks) needs 50 clicks to reach the end; follow-up is visible-range virtualization (`v.list`).
  - A pasted newline becomes a space (single-line fields).

### D6 — Native host key routing (polish pass; live NOT verified)
- **Cmd+Z:** the Edit menu's `undo:`/`redo:` key equivalents exist (`mac/shell_mac.m:2102-2104`) but the live poll loop skips the Edit menu for Cmd chords (`menu_bar_perform_key`, `:2197`), so Cmd+Z reaches the app as `EV_KEY` (`a=122`, mods=1; `:3120-3180`) -> `HostEvent.input` (`window/core.blood:501`) -> `Input.Key{Char 122}`. No `undo:` handler and no menu->Input hook exists. Likely real cause (ours): undo was bound only when no block was mounted (`!s.act`); while editing, Cmd+Z went to the focused field's own history and never touched the document. Fix: Cmd/Ctrl+Z and +Shift are now also `on_key`-bound on each line field -> `Msg.Undo/Redo` (commit the edit, then undo it as one core step).
- **Enter:** Return is `named_key_code` 13 (`:2613`), skips the IME branch unless marked text exists (`:3126`), is pushed as `EV_KEY` 13 -> `KeyIn.Enter` (`window/core.blood:1263`). `doCommandBySelector:` (`:1651`) is irrelevant to this path. `FieldSpec` has no submit/commit callback (`view.blood:2206`), so an `on_key` binding is the only route. `translate_mods` (`:2576`) emits only the four modifier bits. No host-level swallow found; root cause unproven. Bindings now: `.Enter` + Shift+Enter (redundant Char 10/13 dropped). Duplicate-id lead (`routing/authority.blood` `sync_keys` fails closed on same-frame duplicate ids) is unlikely: ids are `owner.child("on_key").index(key.hash()).index(mods.hash())` (`view.blood:2720`), distinct per key and mods.
- **Filter:** `/` has no menu key equivalent and arrives as `EV_TEXT`; nothing in the host treats it specially. Matching is on the full path (`filter_tests`). Not re-tested live.
- **Tests:** `app/keys_tests.blood` now feeds `ui.engine.HostEvent` (`EV_KEY`) through `HostEvent.input` (same decode the host uses). Live window could not be driven here (osascript unavailable).
- **DIAG v0.1 (remove after live key verification):** muted `last: <Msg>(<arg>)` line under the main header, set in `update_pure` for Activate/Enter/Back/LineUp/LineDown/EscEdit/Undo/Redo/Filter. If it does not change on a keypress, the key never reached the app.

### D6 — v0.1 visual polish (2026-12-23)
- **Frontmatter:** core `BlockKind.Frontmatter` (line 1 exactly `---`, closed by `---`/`...`, LF or CRLF; unterminated or not at byte 0 => ordinary parse; md runs on the remainder, offsets shifted). Rendered as a compact muted mono `key: value` strip on a #161616 panel with a 1px #262626 border; click activates the line editor as usual.
- **Palette:** canvas #0a0a0a, panels #161616, borders #262626, muted #8a8a8a, text #e6e6e6, crimson #c8102e ONLY on the active-block border, the selected file row accent bar and the dirty dot. Quote bar, link chips and missing chips are neutral. Guard (amber) and error (red) colours kept as functional signals.
- **Insets:** 34px top inset on sidebar and main for the macOS traffic lights; 1px vertical divider between them.
- **Editor panel:** bordered crimson panel around the line fields, caption `Esc done · Shift+Enter split · Cmd+Z undo · Cmd+S save`. Field labels are "" (accepted by ui). The wrapper adds an `editor` node, so `line_id` is now `root/main/doc/editor/e<j>`.
- **Tables:** header row on a #1c1c1c bar plus body rows via `v.row` of `.Fill` `v.col` cells, separator row dropped, split on unescaped `|` (`table_cells`). Compiles, render and headless draw tests pass; **not verified in a real window** (column alignment across rows relies on equal `.Fill` shares). Fallback if it misaligns: the old mono text.
- **Build:** plain `blood build app.main` fails with errno 21 because the default output name `app` collides with the `app/` directory; use `-o <path>`.
- **Activate finding:** not an app bug. `Msg.Activate` routes through `is_pure` and mounts the block (test P4). The apparent failure was a test artefact: a headless `Scene.step_with` after mutating state outside dispatch does not redraw, so the editor was not in the slab. Mutate via `ui.dispatch_with` (P3).

### D6 — v0.1 layout + final polish (2026-12-23)
- **Layout:** full-width top bar (78px traffic-light clearance, `Bloodmark`, note title + dirty dot with the vault path as a caption, New/Save/Undo/Redo group), 1px hairline, then sidebar (filter + tree only; New Note name field appears at its top when toggled) | 1px hairline | main. Title = frontmatter `title:` else first H1 else filename stem (`doc_title`, render.blood). `line_id` is now `root/body/main/doc/editorw/editor/e<j>`.
- **Palette:** sidebar/top #0d0d0d, canvas #121212, hairline #202024, selected row #1b1b1f + 2px crimson bar, panels/code/frontmatter/active block #18181b with #27272c borders. Not styled: the filter and New Note fields (ui.FieldSpec only carries a font; they keep the theme look).
- **Font by name:** `ui.Font` has NO family/name field (slab/slab.blood:792, only `face: u8` slot + size). `ui.FACE_MONO` has one weight, so bold/semibold mono is impossible with built-in slots. Family names ARE accepted by `Runner.font(face, spec, weight)` (app/runner.blood:552; macOS `family_desc`, mac/metal_mac.m:1079,1122) but only for slots >= `ui.FACE_USER`. We register "SF Mono" (installed here) at FACE_USER (regular), +1 (weight 2, semibold), +2 (weight 3, bold) in `main.blood` and use those via `face_reg/semi/bold()`. All body text is 14px. Headless tests don't register them. **Not seen in a real window:** if CoreText finds no "SF Mono" the faces silently fall back.
- **Headings:** colour + weight only: H1 #d9452b bold, H2/H3 #c98a4b semibold, H4+ amber regular. Body #d8d8dc, muted #7a7a82. Reading column: `max_w: 760` on the doc scroll, left-aligned, 32px main padding.
- **Return does not split live (known v0.1 limit):** pkg/ui has no submit hook for single-line fields. `FieldOperation` is `Select, Type, Commit, Paste, Backspace, ForwardDelete, Cut, Undo, Redo` (field/input.blood:110) and `Commit` is the IME commit (`field_commit`, slab/field.blood:828-837), not Enter. `FieldSpec` has no callback (D6 native-host note). So only `on_key(.Enter)` could work, and it does not reach the app in the live host. Not root-caused. Fallback shipped: a "Split line" button in the active-block panel. `State.foc` records the last line that sent `Msg.Line`; `Msg.SplitFocus` splits it at its stored caret and focuses the new line. The `on_key` Enter/Shift+Enter bindings are kept (they work headless) but the hint no longer advertises them.
- **Active block:** #18181b panel, 1px #27272c border, 2px crimson left accent, hint `Esc done · Cmd+Z undo · Cmd+S save`.
- **Vault list:** `vault_list` skips any file whose basename lowercases to `agents.md` (core test added).
- **Removed:** the DIAG footer, `State.last` and `diag_name`.

### D6 — True-dark canvas, top bar, wordmark (2026-12-23)
- **Gray canvas root cause = colour space, not a default surface.** `ui.Color` floats are *linear* sRGB (pkg/ui/gpu/abi.blood:5); Metal samples them straight to an sRGB target. `hx(13,13,13)` (bytes/255 fed in as linear) is 0.051 linear, which displays as about #3e3e40. Our styles set `bg` explicitly everywhere, so no theme/window surface was painting over them. Fix: `sx()` in app/view.blood wraps `ui.Color.srgb(r,g,b,a)` (gpu/abi.blood:78, IEC 61966-2-1 table) and is used for every surface, border and hairline (top/side #0d0d0f, canvas #121214, elevated #161619). Text and accent colours (fg, muted, crimson, verm, amber, red) still go through `hx` so they render exactly as before.
- **Wordmark font:** `Runner.font` -> `blood_ui_font` (mac/shell_mac.m:3546) -> `ui_metal_register_face` (mac/metal_mac.m:1122): a spec containing `/` is a font file path, anything else is a family or PostScript name resolved through CoreText (`family_desc`). Astloch is NOT installed (nothing in ~/Library/Fonts or /Library/Fonts) and must not be downloaded or loaded by path, so nothing was registered; the wordmark is SF Mono bold at 28px. To use it: install Astloch yourself, then add `r.font(ui.FACE_USER + 3u8, "Astloch-Bold", 3u8)` in main.blood and point `Sty.brand` at that face.
- **Traffic lights:** pkg/ui has no inset/titlebar-height option. mac/shell_mac.m:2375-2381 hard-codes Titled|FullSizeContentView with a transparent titlebar and hidden title; the lights stay at the AppKit default position. We keep the 78px left clearance and a 56px bar so they sit inset.
- **Top bar:** full width, three sections: a 260px brand section (sidebar width), a title/breadcrumb column starting at x=293 (260 + 1 hairline + 32 main pad), then a flex gap and the New/Save/Undo/Redo group pinned right (16px inset).
- Filter field and note list are #161619 surfaces with 1px hairline borders, radius 8 and 10 (`Style.radii` exists for per-corner radii, but a whole-container radius was used).
- **Astloch bundled (AGENTS.md exception 2026-12-23):** main.blood registers `app/assets/Astloch-Bold.ttf` by path on `FACE_USER + 3` (`face_brand()`), wordmark 34px. The return value is not surfaced to the user; if registration fails the face falls back silently. Path is CWD-relative (repo root).
- **Top bar buttons were mid-bar because `ui.Box.w` defaults to Fill:** the right-hand `tb` row and the `tt` column each took half the free space. Fix: `tb` is `w: .Hug`, `tt` is `.Fill`. Locked by app/topbar_tests.blood (headless rects: Redo right edge = width - 16, vertical centre 28 of 56, title x == note body x), at 1180 and 1600. "No note open" removed.

### D6 — UX pass: compact bar, telemetry, keyboard, CLI hook (2026-12-23)
- **Top bar:** single row, 38 px. Astloch wordmark at 23 px, with the 78 px traffic-light clearance kept. The path sits inline at x=293 (the note body x): muted folder prefix `a / b / `, bright filename, crimson dot when dirty. New/Save/Undo/Redo are compact buttons pinned 16 px from the right edge. Geometry tests use a 0.01 tolerance (float layout is off by about 1e-4).
- **Status bar:** 25 px, #0d0d0f with a 1 px #202024 top hairline, 11 px muted mono. Left: `load: X.X ms`, `N blocks`, then the transient status (it moved out of the main pane). Right: key hints, then `frame: X.X ms · N fps`.
  - **Load time:** `do_open` is timed with `std.sys.Clock.now()` (monotonic ns), around vault_load + parse/render. `do_open` now `needs { std.sys.Fs, std.sys.Clock }`, and tests provide `std.sys.Clock.Live`.
  - **FPS (no redraw loop):** repaint is event-driven, so nothing is requested for the counter. The runner loop in `main.blood` records `Clock.now()` into a 30-entry ring (`State.frames`) just before each real `draw` and stores the measured draw duration in `State.fdur_ns`. fps = (frames − 1) / span over the frames no more than 1 s older than the newest one. With fewer than 2 such frames (idle, or the first frame after a pause) the bar shows `idle`. The value only updates when something else triggers a frame. Code is in `app/telemetry.blood`.
- **Keyboard:** Up/Down step to the previous/next visible sidebar leaf (filter and collapsed folders respected, no wrap; first/last if the current note is not listed; ancestors expand through `do_open`). They are bound only when no block editor, no New Note field and no guard prompt is showing. Cmd+K / Cmd+F focus the filter; Esc inside the filter sends `Cmds.focus(Id.none())` and keeps the query. Cmd+N opens New Note and focuses it (`State.foc_req`, applied in the runner). Cmd+[ / Cmd+] walk `State.hist`/`hix`; a normal open (sidebar, chip, create, Up/Down, guard Save) truncates the forward entries and appends; back/forward do not add entries. All of these go through the Save/Discard/Cancel guard (`Pend.Hist` for history). Not done: scroll-into-view for the selected sidebar row (no ui API found). The Up/Down binding stays active when the filter field has focus, which makes it step through the filtered results.
- **CLI hook:** `--open <rel>` (or `--open=<rel>`), parsed from `std.os.args()` (needs SystemEnv); unknown args such as the ui host's `--headless-render <png>` and `--frames N` are ignored. The path is checked with `core.path_error` and opened via `do_visit` → `do_open` → `core.vault_load`, so the core escape and symlink guards apply. On failure the app starts normally with no note open and shows an error status.
  - **stdout records (local only):** `BLOODMARK_READY note=<path> load_ms=<X.X> blocks=<n>` once per successful load (CLI, sidebar, history). `BLOODMARK_ERROR open=<path> reason=<slug>` for a failed `--open`. `BLOODMARK_ERROR fatal=no_sandbox` when sandbox_notes/ is missing.
  - Reason slugs: `empty absolute backslash nul control traversal empty_segment not_markdown` (path_error) and `bad_path escape not_found exists not_utf8 io` (vault). In the path field, spaces and control bytes are written as `_`.
  - Records are queued in `State.out` and written by `flush_out` (`write_out_or_broken_pipe`, `SystemStdio`) after every update. Writes are unbuffered, so no flush call exists or is needed. Formatting lives in `app/cli.blood`.
- **Not exercised in a real window:** the Esc-in-filter binding, the Cmd+K/N focus requests landing on the right widget, and `--headless-render` combined with `--open`. Headless tests cover the Msg logic and the real Input.Key to Msg routing for Cmd+K/F/N.

### D6 — Named-key routing: window-scope fallback (2026-12-23)
- **Symptom:** live, Return in a line field never reaches `on()`; Cmd+Z works. Headless tests (even after a real pointer click: `eph.focus == line`) pass.
- **Traced, not root-caused (pkg/ui read-only):** host pushes `EV_KEY` 13 / 0xF701 (`mac/shell_mac.m:3126-3150`; `named_key_code` :2613). The Runner path (`runner.blood:2161` poll_and_begin_route -> `advance_route` :1978 -> `RouteDriver.begin_step` `window/core.blood:825` -> `route_start_dispatch` :679 -> `begin_host_dispatch` :644) decodes via `Window.event_input` (:556) to the same `Input.Key` as the tests and reaches the same `step.blood:4049` (`bound_key_slot` before `own_key`). Focus-owned bindings additionally require `binding.owner == w.eph.focus`, matching layer and displayed-keys length (`step.blood:3601,3616`); window-scope `v.key` bindings have no focus condition (`:3628+`). Live-only difference in that gate is the leading suspect; no Runner-level headless repro exists (Runner event injection is via private fields in `app/runner_internal_tests.blood`).
- **Workaround (app/):** while `s.act && !s.fin && !s.new_open && no guard`, `draw` also binds window-scope Enter, Shift+Enter, Up, Down, Escape and (caret at col 0, foc>0) Backspace to `Msg.*(s.foc)`. `State.foc` is kept current by Line, split, join, LineUp/Down. `State.fin` (filter/new-name field in use) disables the block so Backspace/Enter in those fields are not swallowed. Field-scoped `on_key` kept: owned bindings are matched first (`step.blood:3663`), so one keypress yields one Msg (test: no double split). Tests in `keys_tests.blood` clear `eph.focus` and assert the fallback.
- **Limit:** clicking the filter box without typing leaves `fin=false`; Backspace there with a stale col-0 line caret could join lines.

### D6 — Incremental re-render on block commit (2026-12-23)
- **Problem:** `commit_edit`, undo and redo called `rebuild()` = `render_note` over all blocks: about 153 ms per Esc / block switch on giant_ledger.md (7,500 blocks, 10.6k lines).
- **Design (app/ only):** `State` keeps `rl` flat (draw code unchanged) plus a snapshot of the last rendered text (`snap`) and spans (`sig`). `State.rerender` diffs old vs new: common byte prefix `p`; leading blocks with `end <= p` and an identical span are kept; trailing blocks whose span equals the old one shifted by the length delta, that start after `p`, and whose whole text tail is byte-identical (one slice compare) are kept. Only blocks in between go through `render_one`. If block and line counts are unchanged the middle lines are replaced in place; otherwise the vector is rebuilt and the trailing lines get their `block` index shifted. `render_note` is now a loop over `render_one`.
- **Fallback to full `rebuild()`:** no note, empty snapshot, snapshot length != last old span end (stale), or an empty new span list. If only the tail compare fails the suffix is re-rendered (`b = 0`), still correct.
- **Verified:** `app/incr_tests.blood` runs 400 random edit/split/merge/undo/redo steps on a mid-size note (frontmatter, list, quote, code, table, wikilinks), asserting `rl` == `render_note` after each step; the giant_ledger perf test also checks equivalence.
- **Numbers (BLOOD_NO_VERDICT_CACHE=1, repo root):** commit_edit on block 10: **153 ms before, about 14.4 ms after**. Of that, about 12.8 ms is core's `Note.deactivate_block` (`compute_spans` over the whole buffer, out of scope here); the re-render itself went from about 140 ms to about 1.5 ms. Next lever, if wanted: incremental span recompute in `core`.

### D6 — Final audit pass (2026-12-23)
Visual system: see DESIGN.md.
- **Batch 1:**
  - Single sRGB palette in `app/palette.blood`; lowest text contrast 4.92:1. Crimson #d6335a is held to WCAG 3:1 for graphics only.
  - Native minimum window size via `WindowKind.Standard.min` at 760x480.
  - ui has no native text truncation, so `ellipsize()` / `row_budget()` exist (app-side middle ellipsis).
  - Hidden-sidebar alignment: body/title x=224.
- **Visual-check fix:** the live render showed `unicode_and_entities.md` wrapping at depth 2 (budget assumed 7.8 px/char; 13px semibold mono is about 8.1). `char_w` is now 8.1, sidebar pad 12 to 10 and row pad 8 to 6, so a 23-char name fits at depth 2.
- **Batch 2:**
  - Accessibility: `v.describe(flags, name)` on sidebar rows, because derived naming never fires for clickable rows. Editor lines are labelled; empty lines carry the name via describe. `EXPANDED` / `SELECTED` flags are exposed.
  - Perf: incremental re-render took commit_edit on giant_ledger from 153 ms to 14.4 ms; core span recompute (~12.8 ms) is the remaining cost. The perf test bound is 40 ms to avoid flakes.

### D7 — v0.2 link index, backlinks, full-text search (2026-12-23)
- `core/index.blood`: pure `scan_links`/`build_index`/`backlinks`/`search` + thin `index_vault` (`needs { std.sys.Fs }`, via vault_list path validation).
- `md` exposes no inline-link span offsets (api-notes §10), so `[[...]]` is scanned over raw bytes, skipping fenced and inline code. `[[#h]]` self-heading links have no target and don't count as backlinks.
- Wikilink resolution (`resolve_link`, `path_base`, `path_stem`) moved from app/ into core; app now calls `core.*`.
- Search folds case for ASCII only so byte offsets stay exact; non-ASCII matches exactly. Results are ordered by path then offset and capped.
- Perf on the real vault (307 notes): index 52–102 ms, full-scan search 9 ms. `std.tasks.parallel_for` not needed. The perf test only measures from the repo root (it skips under `core/`).
- Backlinks UI: `Index.update(ix, path, text)` re-indexes only the edited note on commit, undo, redo and new note; Discard re-indexes from disk. The index is built once in `init_state`. Mention rows are named "Mention in <note>, line L" via `describe`.
- `ui` has no scroll-to API for a plain `Scroll` (`VList.scroll_to` only), so opening a search hit extends `s.shown` until the hit's block is rendered, without scrolling to it.
- Search UI (⌘⇧F): `State.run_search` runs on every `Msg.Search` (9 ms full scan, no debounce); the status hints dropped "↑↓ notes" to fit the new ⌘⇧F hint at 760 px.
- Crash safety (`core/fault_sweep_tests.blood`): sweeps `vault_save` (existing note), `vault_create`, and `vault_create` into a new directory. Each run injects EIO at every write op (N=1) and every metadata op (4/5/5), a disk-full limit at every size up to the run's need, and short writes; about 106–107 fault points per operation before short writes were added. Every run leaves the note exactly old or exactly new, with no stray files, an error returned and the note still dirty. No bugs found in `core/vault.blood`.
- Caveats: SimFs applies a whole-file write as one op, so a mutant that swapped `write_atomic` for plain `Fs.write` still passed. The sweep proves old-or-new under injected errors, not that `write_atomic` is the reason. `write_atomic` is an atomic rename without fsync, so the claim is "never torn or corrupted", not durability after power loss.

### D7 — Verified statechart of the unsaved-changes guard (2026-12-23)
- **Model** (`app/guard_spec_tests.blood`, `@derive(verify.Statechart)`): states Clean, Dirty, Prompting(Open|New|Back|Fwd|Quit), Quitting, plus ghost fields (edit count 0..2, note id mod 3). Events: Edit, Save, SaveFail, Open, New, Back, Fwd, Quit, PromptSave, PromptSaveFail, PromptDiscard, PromptCancel. 42 reachable states, 432 edges, explorer verdict PROVED (invariant: Clean/Quitting have 0 edits, Dirty/Prompting have some).
- **Proven over every reachable edge:** (a) edits vanish only through a successful Save/PromptSave or PromptDiscard, and a failed save changes nothing; (b) Quit from Dirty always goes to Prompting(Quit) with edits intact, and Quitting is entered with edits only from Prompting(Quit) via save or discard; (c) PromptCancel is always enabled while prompting and returns to Dirty with the same note and edits; (d) all four phases and all five pending kinds are reachable, only Quitting has no action, and Quitting is reachable from every state.
- **Conformance:** a seeded random walk (60 walks x up to 40 steps, MemFs) drives the real `State.update` and asserts after every step: phase and pending kind (Hist maps to Back/Fwd via `pend_hix` vs `hix`), `dirty()` == edits > 0, prompt open, `cur` changed iff the model navigated, edit text still present, and Cancel/failed save leave the note and editor text untouched. Every action kind is exercised. Back/Fwd with no history target is a real no-op and is checked as a stutter. Failing saves are injected by pointing `s.cur` at a non-.md path so `vault_save` fails its path guard (same `do_save` failure branch as an I/O error; I/O faults are covered in core/fault_sweep_tests).
- **Model follows the app, not the spec wording:** a failing PromptSave stays in Prompting (prompt still open, edits kept, retry or Cancel possible); it does not drop back to Dirty. While prompting, Open/New/Quit replace the pending action and Back/Fwd are ignored. Not modelled: Undo/Redo, failing loads or creates (none drop edits).
- **Bug found and fixed:** Cmd+S / the Save button (`Msg.Save`) while a prompt was open saved the note but left the prompt up, so the guard claimed unsaved changes for a clean note and Cancel then landed in Clean instead of Dirty. The conformance test caught it (it fails again if the fix is reverted). Fix, `app/state.blood`: `.Save` now runs the pending action after a successful save, exactly like the Save choice. No edit loss either way.
- **Diagram:** `docs/guard.mmd` (rendered by `verify.Spec.render_statechart`) and `docs/guard.md`. Drift check: yes, a test reads `docs/guard.mmd` through `std.sys.SystemFs` and compares it to the rendered string (verified to fail on an edited file); it only reads when run from the repo root (detected via `package.lock`) and is skipped under `core/`. Regenerate with `blood test -k 'guard diagram' --show-output`-style output if the model changes.

### D6 — Incremental span recompute (2026-12-23)
- `Note.deactivate_block` re-parses only blocks `[i-1, i+1]` around the active block and reuses the prefix and suffix spans. Offsets are already current because `replace_in_active` shifts the suffix as it edits, so no delta shift is needed at deactivate time. Falls back to the full `compute_spans` when: the window is the whole buffer, the old block is `Code`/`Frontmatter`, the edited text contains `\`\`\``, `~~~` or a `---`/`...` line, or the re-parsed first/last window span differs from the reused neighbour (merge/split).
- Property test 9d compares incremental spans with a full parse after random edits (fence, tilde, rule, setext, table, indented-code fragments).
- commit_edit on giant_ledger block 10: about 23 ms before, about 11 ms after (same machine, same session). Bound tightened 40 ms -> 25 ms.

## D7 — Allocation budgets + bench gate (2026-12-23)
- **Budgets (`@budget(max_heap_allocs: 0)`, runtime trap, enforced under `blood test`):** `core.path_error`, `core.fence_of` (link scanner inner loop), `core.frontmatter_len`, `app.row_budget`. All four passed unchanged on the full suite. A probe on `app.ellipsize` trapped (`heap_budget_exceeded`, from the `"${a}…${b}"` string it builds), so it has no budget: it allocates by design (returns a new `str`), and the probe also proved the budgets really are enforced.
- **Benches:** `core/bench.blood` (`bench_ledger_load`: 7,500-block synthetic ledger parse; `bench_block_commit`: activate/edit/deactivate block 10; `bench_index_build`: 300-note index; `bench_vault_search`). Bench fns must be `pub fn bench_*(mut b: std.perf.Bencher) -> u64` with no `needs`/`fails`, so there is no Fs and no giant_ledger.md, hence the synthetic text. No `app` bench: `app` state needs Fs and the ui host. Checksums must not depend on the iteration count (it adapts to the clock), so each bench stores the last iteration's value, not a sum (a sum gave `CHECKSUM_MISMATCH` and exit 1). Typical (-O3): ledger_load 0.9 ms, block_commit 37 us, index_build 8.5 ms, vault_search 5.3 us.
- **Gate:** `scripts/bench_gate.sh save` writes `.blood/bench/core.jsonl`; `scripts/bench_gate.sh` runs `blood bench core/bench.blood --compare core`. Exit codes (`bench.blood:927`, `BENCH_EXIT_REGRESSION`): 0 clean, **2** confirmed regression, other non-zero (1) integrity/build error such as a checksum mismatch; the script adds 3 for "no baseline". Thresholds (`bench.blood:649-658`): heap_bytes > +1% and >= +64 B/iter (0 -> >0 always convicts), buffer copies > +0.5% and >= +1/iter, peak RSS > +10% and >= +4 MiB (3/3 passes), wall time by ratio CI confirmed across 3 passes. Verified by adding a 2000-element Vec per commit: exit 2 with `ALERT: BENCH_REGRESSION core.bench_block_commit heap_bytes`.
- **Baseline is NOT in git.** The jsonl records `head`, target and wall-clock ns, which are machine-specific; `.blood/` is already gitignored. Each machine runs `scripts/bench_gate.sh save` once.

## D8 — Ecosystem review & vendored packages (2026-12-23)
Full write-up: `docs/ecosystem-report.md`.
- **Approved by the user (2026-12-23):** vendor `humanize`, `nfd`, `mrkdwn` under `vendor/` (see `vendor/README.md`, AGENTS.md exception). Workspace members: `core`, `app`, `vendor/humanize`, `vendor/nfd`, `vendor/mrkdwn`. Workspace deps resolve by bare name (`Dep { name: "nfd" }`); `toolchain` is workspace-root-only, so it was dropped from humanize's manifest.
- **nfd in search:** `core.search` keeps the zero-alloc ASCII fast path when query and text are both ASCII; otherwise it uses `nfd.find_all` (offsets are into the original text), so `cafe` finds `café`. Bench gate clean (exit 0).
- **mrkdwn as oracle only:** `core/oracle_tests.blood` asserts `md.to_html_with(.CommonMark)` == `mrkdwn.to_html` on 17 constructs; all agree. Not used at runtime: Bloodmark has no HTML export (writes are .md-only) and `md` already covers GFM. One-off timing on 604 KB: md 78 ms, mrkdwn 29 ms, identical output.
- **humanize in app:** status bar shows `N words · M min read` (`core.word_count`, 200 wpm), computed in `State.rebuild/rerender`, not per frame; reflects committed text (the active block updates on deactivate).
- **Parity findings vs blood-wikilink / blood-frontmatter (ported to `core/parity_tests.blood`):** all offset/fence/inline-code/CRLF/unicode/embed cases already agreed. Two gaps fixed: (1) `\[[x]]` (odd backslash run) was still a link, now escaped like the reference; (2) frontmatter after a UTF-8 BOM was not recognised, now a `Frontmatter` span (BOM included, tiling invariant holds).
- **Not done:** Blood 0.0.20 (published 2026-12-23) not installed; `blood update` needs explicit approval (AGENTS.md). Nothing here was verified against 0.0.20.

### D6 — Return splits at the live caret (2026-12-23)
- **Root cause (verified by a failing headless test):** `State.split_line` read the caret from the app's own `TextField.selection`. ui keeps the live caret in `scene.eph.caret`/`eph.selection` and only sends a `FieldChange` (with selection) when the text changes, so after arrow keys or a click with no typing the app copy stayed `{0,0}` and Return split at column 0 ("Return just returns the line"). Repro: focus a line "hello world", Home, Right x5: app selection 0, eph caret present; Return gave `"" / "hello world"`.
- **Fix:** `sync_live(mut s, scene)` (`app/state.blood`) copies eph selection/caret onto the line field whose id matches; the Runner loop in `app/main.blood` calls it on `r.live[ix].session.scene` just before `update` for every message. Uses only public fields; ui untouched. Filter/new/search fields are not line fields, so they are unaffected.
- **Not fixed / unverified:** the Backspace-joins-line binding (`view.blood`) is chosen at draw time from the same stale app selection (`sel == 0,0`), so Backspace mid-line after an arrow-only move may still bind to join. Needs its own test. The tests call `sync_live` explicitly before Return because the headless `input_with` handler has no scene access; the runner hook itself is not exercised headlessly.

### D7 addendum — index update and search without whole-note copies (2026-12-23)
- **Cause:** `Index.update` called `index_of_path(ix.clone(), ..)` per existing backlink of each resolved link (a whole-Index copy, texts included, O(links x backlinks) times); `search` did `text.to_owned()` per ASCII hit and `own_t.clone()` per nfd match, and `line_of` rescanned from byte 0 per hit.
- **Fix (`core/index.blood`):** params already borrow, so the `ix.clone()`/`text.clone()` arguments were pure waste and are gone. `index_of_path` is a binary search over the sorted `paths`; the backlink insertion point compares `b.source <= path` directly. `snippet_of`/`line_of` take `view str`; the nfd path passes the borrowed text and counts lines incrementally (matches ascend). `Index.update` still equals `build_index` (equivalence tests green).
- **Measured** (`app/perf_tests.blood`, real vault, 307 notes, best of 3 for search; skips without `sandbox_notes`; bounds update < 20 ms, search < 30 ms). Hero note = `master_price_index.md` (12 links); synthetic = it rewritten to 50 links to the most-linked target (21 backlinks); search "garnet", limit 200.
  | | before | after |
  |---|---|---|
  | update, hero note | 19.7 ms | 1.4 ms |
  | update, 50x link to top target | 244 ms | 5.0 ms |
  | search, full vault, 200 hits | 19.7 ms | 19.1 ms |
  | search, giant_ledger only, 200 hits (nfd path) | 115.6 ms | 18.3 ms |
- Full-vault search is dominated by nfd work on other notes, not copies; unchanged. It swings with machine load (one parallel-suite run hit 32 ms), hence best-of-3.
- **App (`app/state.blood`):** `OpenHit` behind the unsaved-changes prompt stores `pend_hit`/`pend_off`; `run_pending` reveals the hit (`State.reveal`) after a successful open, Cancel clears it, and a later plain `Open` resets it. Undo/Redo use `commit_quiet` so the commit no longer reindexes before the undo does (reindex runs once; if there is nothing to undo, the committed change is still reindexed). `discard_and_run` loads from disk once and reuses the note for both the index and the fallback reload. Tests: three `SR: OpenHit ...` cases in `app/search_tests.blood`.

### D7 addendum — two themes and the crossfade (2026-12-23)
- **Theme as data** (`app/theme.blood`, `app/palette.blood`): `Theme { pal, face ids, sizes }`, `bloodmark()` / `cinnabar()`, `theme_of(id)`; `make_styles(v, theme, dim)`. All faces are registered once at startup on slots FACE_USER+0..10 (SF Mono x3, Astloch, JuliaMetal, Inter x3, OpenMono x3); only the font files listed in AGENTS.md are loaded.
- **Crossfade mechanism: two-phase, via ui motion.** `Msg.ToggleTheme` sets `fade=1` (ignored while fading) and `fade_req`; the runner schedules `sink.after(130ms, Msg.ThemeSwap)` (same pattern as `foc_req`). While `fade==1`, `make_styles(dim)` gives main and sidebar `opacity: 0`; `ThemeSwap` flips `theme`, clears `fade`, opacity returns to 1. The ease is `Style.transition: .Curve(Spring { duration: 0.12, bounce: 0 })` on main, sidebar, root, top bar, status bar and the rules, so opacity and backgrounds animate (slab/motion.blood:735,794; api-notes §10 A2/A3). No timers beyond the single `after`; repaint stays event-driven (§9), so idle stays idle.
- **Not observed live:** headless rendering can't drive a toggle (no input to real windows), so the visual fade was verified by design/build/tests only: state transitions are unit tested, the static render of each theme was inspected. Text colour and size are not animatable (A2), so they change at the swap while content is at opacity 0. `Curve` also opts those nodes into FLIP layout springs (e.g. main slides when the sidebar toggles). If the timer message is ever lost the pane stays dim, so a stuck `fade` would need a restart.
- **Persistence: none.** The app may only write `.md` files, so the theme is never saved; default Bloodmark each launch, `--theme cinnabar` (parsed like `--open`) for the test rig.
- **Top bar:** the theme button is first in the right group so Redo stays pinned 16px from the edge (existing geometry tests unchanged); `tb_w` 304 -> 394. At 760px the path budget hits its 8-char floor with the sidebar open; non-overlap is tested in both themes.
- **JuliaMetal at 14px:** readable and on-grid, but fraktur capitals V/W/S are ambiguous (V looks like D). Kept as specified.
- **Chrome font theme-independent (2026-12-23):** all chrome is OpenMono (Regular/SemiBold) at the same sizes in both themes (13 rows/buttons/chips, 14 path, 12 captions/status); only note content differs per theme. SF Mono is no longer registered or referenced (slots renumbered: Astloch, JuliaMetal, Inter x3, OpenMono x3). OpenMono advance is exactly 600/1000 em (hmtx), so `char_w` 8.1 -> 7.8, snippet advance 7.3 -> 7.2 at 12px; `row_budget(2)` is now 24 (unicode_and_entities.md still fits). Theme button is a fixed 90px (`theme_w`) so the group never moves; test `TH chrome geometry is identical in both themes` compares rects of top bar, path, buttons, sidebar rows, search row, status texts and mention rows (tree and search modes). Headless `welcome.md` renders of both themes show identical chrome apart from wordmark, theme label and palette.
- Cinnabar editor line fields are OpenMono while its rendered paragraphs are Inter, so the "same grid" property only holds in Bloodmark (as specified).

### D8 addendum — vault lint and the Problems panel (2026-12-23)
- **Rules (`core/lint.blood`):** `BrokenLink` (wikilink target resolves to no note), `BadFragment` (`[[note#Heading]]` / `[[#Heading]]` where the heading does not exist; compared trimmed and case-insensitively, ATX and setext headings, frontmatter and fenced code ignored, `#^block` ids not checked), `DuplicateTitle` (two notes share a title). Links inside code fences are ignored. Issues carry path, byte offset, line, kind and detail, sorted by path then offset.
- **Real vault result:** 2 BrokenLink, 1 BadFragment, about 50 ms for a cold full lint of the 307-note vault.
- **Lazy relint:** an eager relint inside `reindex` re-parsed giant_ledger's headings on every block commit and pushed `commit_edit` to 54.9 ms (bound 45 ms). Now `reindex` only sets `lint_stale = true`, and relints only if the Problems panel is open. `relint_if_stale` runs on Save, open, create, discard and when Problems is opened; `init_state` relints directly. Commit, undo and redo never relint. `LintMemo` still caches headings per unchanged note text.
- **Consequence:** the status-bar "Problems (N)" shows the last computed N. It may lag unsaved edits until Save or open. Accepted. `commit_edit` returns to about 15 ms.
- **Attribution:** Rules inspired by raythurman2386/muninn-vault-lint (MIT); independent implementation.
- **Tests:** `core/lint_tests.blood`, `app/problems_tests.blood` (⌘⇧P, grouping, row click through the guard, count drop after a link-fixing edit and Save, status bar at 760 in both themes).

### D9 — Blood 0.0.20 upgrade (2026-12-23)
- The user ran `blood update`. `blood check` then refused the 0.0.19 lock pins ("expected refs/tags/v0.0.20"). `blood pkg update` re-pinned 11 built-in packages (md, ui.*, verify, abi, ansi) and needed no source changes.
- Results on 0.0.20:
  - `blood check` ok.
  - `BLOOD_NO_VERDICT_CACHE=1 blood test` 300/300.
  - `blood build` ok.
  - `smoke_rig.py --screenshots` 15/15.
  - `bench_gate.sh` exit 0 against the 0.0.19 baseline (block commit 37 µs, index build 8.5 ms, ledger load 0.91 ms, search 4.7 µs).
- Not re-checked: whether 0.0.20's `ui` adds multi-line input or inline styled runs (the D6 limits). Those workarounds still stand.
