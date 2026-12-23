# Bloodmark — Project Rules

Experimental, local-only Obsidian-style Markdown editor built in Anomaly Co's Blood (`https://github.com/anomalyco/blood`), strictly inside this working directory.

## Hard Safety Guardrails
- **Offline & local only:** Never import or use HTTP, sockets, gRPC, TLS, or crypto packages. No telemetry, remote URLs, or shell/subprocess execution from the app.
- **No unsafe or native escape hatches:** Never use `std.Unsafe`, never enable FFI, and never add third-party packages. Stick strictly to Blood's standard library and built-in packages (`md`, `ui`, `verify`).
  - **Sole FFI exception (approved 2026-12-22):** `app/package.blood` may set `allow_ffi: true` (plus `allow_callbacks: ["blood_ui_live_relayout_cb"]`) ONLY on the built-in `Dep { name: "ui", source: .Blood }` (and `ui.app` if used) so the native window host links. `core/` stays 100% FFI-free. Our own source must never declare an `ffi` field, C sources, `extern`, or `std.Unsafe`.
  - **Vendored-package exception (approved 2026-12-23):** exactly three pure-Blood, `caps: []`, FFI-free, MIT packages are vendored under `vendor/` (source copied in-tree, never fetched): `humanize` (used by `app/`), `nfd` (used by `core/` search) and `mrkdwn` (test-only oracle for `core/`, never linked into the app). Provenance and pinned commits are in `vendor/README.md`. No other third-party packages.
- **No system modifications:** Never curl-pipe install scripts, run `sudo`, modify system directories, or run `blood update` without explicit user approval.
- **Pause on missing OS GPU deps:** If Xcode CLT, Clang, Vulkan, or `wgpu-native` prerequisites are missing, stop and report what is needed instead of installing anything.
- **File isolation:** The app may only read, list, create, and write `.md` files inside `./sandbox_notes/`. Never touch parent directories, `$HOME`, or real user files.
  - **Font asset exception (approved 2026-12-23, widened 2026-12-23):** the app may additionally read, read-only via `ui` font registration, exactly these bundled SIL OFL 1.1 font files in `app/assets/`, each with its licence alongside: `Astloch-Bold.ttf` (wordmark; `Astloch-OFL.txt`), `JuliaMetal-Regular.ttf` (Bloodmark theme; `JuliaMetal-OFL.txt`), `Inter-{Regular,SemiBold,Bold}.ttf` (Cinnabar theme; `Inter-OFL.txt`), `OpenMono-{Regular,SemiBold,Bold}.ttf` (Cinnabar mono; `OpenMono-OFL.txt`). No other non-`.md` file reads.

## Build & Compiler Hygiene
- Do not guess Blood APIs. Load the `blood-api-notes` skill before writing Blood code; if it is empty, run `scout` first.
- Never run `blood lint --fix` on code depending on `ui` (known pre-alpha bug).
- Do not trust pre-existing `.blood/` caches from outside this session. Keep build caches in `.gitignore`.
- Fast loop: run `blood check` after small edits, `blood test` for incremental verification, and `blood run` only after checks pass.
- Pre-alpha bugs: never bypass compiler or ownership errors with unsafe code or FFI. Use a simple, safe pure-Blood workaround or pause with a minimal repro.

## Architecture Boundary
- `core/` holds 100% pure logic (parsing, `BlockSpan` buffer, undo/redo, path validation) plus thin `needs { std.sys.Fs }` vault I/O functions.
- `app/` holds the `ui` shell and state/message/command wiring.
- `sandbox_notes/` holds test notes and the fantasy rock-world vault.
- Log major architectural decisions and pre-alpha findings in `DECISIONS.md`.
