# vendor/ — approved third-party packages

Copied in-tree (no network fetch, no git deps). All MIT, `caps: []`, no FFI/extern/Unsafe. Approved by the user on 2026-12-23 (see AGENTS.md and DECISIONS.md D8).

| Package | Upstream | Pinned commit | Used by | Local changes |
|---|---|---|---|---|
| `humanize` | infinitytmbots/humanize.blood | 50f3ed05d2175d3d718d5a54910e3f00067f39e3 | `app/` status bar (word/reading-time text) | `toolchain` field removed from `package.blood` (workspace-root-only field) |
| `nfd` | tedin7/blood-nfd (Unicode 16.0.0 data, see UNICODE-LICENSE.txt) | 60fc7aee242577ae9a411294793c2f2e32a95b7f | `core/` accent-insensitive search | none (conformance/ and tools/ not copied) |
| `mrkdwn` | Mvrxel/bloody-mrkdwn | c331d9c3b86d02552e31636e983ff8c7ad5bcec2 | `core/` **tests only** (differential oracle vs `md`) | none (cli/, bench/, tools/, assets/ not copied) |

Each package keeps its upstream LICENSE. Do not edit vendored sources; re-vendor from the pinned upstream instead. Upstream is pre-alpha with no release tags, so pins are commits.
