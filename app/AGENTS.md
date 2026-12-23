# app/ — Native UI Rules & Kill-Switch

Do not start `app/` until `core/` passes `blood check`, `blood test`, and Milestone Gate 1 review.

## Conventions
- Follow the exact state/message/command handler pattern verified in `ui.checklist.main` (see the `blood-api-notes` skill). Never guess parameter modifiers or return types.
- Keep `app/` thin: delegate all buffer mutations, block splitting, undo/redo, path validation, and saves to `core/`.
- Never run `blood lint --fix` on any file importing `ui`.

## Primary Target: Single-Window Inline Live Preview
- Left sidebar: `.md` note list, New Note button, Save button, and unsaved (`dirty`) indicator.
- Main pane: Render inactive `BlockSpan`s using `md` styling; render the active `BlockSpan` as an inline raw Markdown text editor with matching visual rhythm where `ui` allows.
- Clicking an inactive block activates it; `Esc` (or clicking outside) returns it to rendered view; keyboard shortcuts handle save and undo.

## Anti-Yak-Shaving Kill-Switch
- If `DECISIONS.md` (or your first 30-minute spike) confirms `ui` lacks reliable focus switching, click hit-testing, or multiline text editing needed for block-swapping without hacking `ui` internals, **STOP immediately**.
- Record the exact missing primitive in `DECISIONS.md` and ship a clean **split-pane fallback** (raw Markdown editor + live rendered preview) wired to the exact same `core/`.
