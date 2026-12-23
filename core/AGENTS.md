# core/ — Headless Engine Invariants

Keep all logic pure (zero `needs { ... }`) except thin vault I/O adapters declaring `needs { std.sys.Fs }`. Use flat structs and closed enums to stay friendly to Blood's lexical ownership checker.

## Single-Buffer Block-Swapping Model
- Store each open note as **one raw UTF-8 buffer** sliced into ordered `BlockSpan` byte ranges (`start`, `end`, `kind`: heading, paragraph, list, blockquote, fenced code, thematic break). Never split the source of truth into disconnected strings.
- **Byte-exact invariant:** Concatenating all `BlockSpan` slices must equal the master buffer byte-for-byte. Activating/deactivating blocks without edits must produce zero diff on save.
- Pure operations required: `activate_block`, `deactivate_block`, `edit_active_block`, `move_prev_block`, `move_next_block`, `merge_with_prev_block`, and a document-level undo/redo stack that survives block switching.
- Parse via Blood's built-in `md` package. Explicitly handle literal HTML entities (`&amp;`, `&#x27;`, `&copy;`) without panicking or silently stripping text, and document behavior in `DECISIONS.md`.

## Path Validation & Safe Saves
- Validate before EVERY file operation: reject absolute paths, `..` traversal (including `a/../../b.md`), backslashes (`\`), NUL bytes, empty filenames, symlinks escaping `./sandbox_notes/`, and non-`.md` extensions.
- Set `dirty = true` on edits and clear ONLY after a confirmed successful save. Use atomic save (write temp file in `./sandbox_notes/` + rename) if `std.sys.Fs` supports it; never truncate an existing file on validation or I/O error.

## Required Tests
Write all filesystem tests with `provide { std.sys.MemFs }` and simulate write failures via `SimFs` or a custom failing `Fs` handler—never touch real disk in tests.
1. Read existing, missing, and empty `.md` files.
2. List `.md` files only (ignore non-`.md` files).
3. Create -> Edit -> Save -> Reload round-trip fidelity (UTF-8, headings, lists, fences, blank lines).
4. Byte-exact `BlockSpan` concatenation and zero-diff focus toggling.
5. Cross-block undo/redo and `merge_with_prev_block` byte fidelity.
6. Path validator rejecting traversal, absolute paths, backslashes, NUL bytes, empty names, and non-`.md` files.
7. `dirty` transitions: clean -> dirty -> simulated write failure stays dirty with prior file intact -> successful save resets clean.
8. Literal HTML entity handling (`&amp;`, `&#x27;`, `&copy;`).
9. `std.Tape` property test fuzzing path validation and random edit/split/merge sequences against the byte-exact invariant.
10. `verify.spec` finite model check (if supported in installed Blood) over `(active_block, block_count, dirty, undo_depth)` proving `active_block` stays in bounds and `dirty` never clears on `SaveFail`.
