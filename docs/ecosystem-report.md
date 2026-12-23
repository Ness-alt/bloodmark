# Blood ecosystem review for Bloodmark (2026-12-23)

Source: github.com/AkashPriyadarshii/awesome-blood (community compile-matrix, not affiliated with Anomaly) plus its discovered list. Research was done by four Haiku workers using the GitHub API and file reads, then partly verified locally (see "What was verified"). Blood 0.0.19 is the local toolchain. Blood 0.0.20 shipped the same day and is **not** installed here (`blood update` needs approval).

## 1. State of the ecosystem

- awesome-blood: 67 curated projects (Apps 41, Libraries 15, Tooling 5, Examples 6), 201 discovered. Its own gates pass (47/47 tests, `verify.mjs` 8 checks, README parity).
- **Only 3 curated projects are verified** (`humanize.blood`, `type-o`, `gyrase`), and "verified" means `blood check` exit 0 on **Linux x86_64 only**: no runtime, no tests, no macOS arm64.
- Only two manual `workflow_dispatch` probe runs exist; the first scheduled rotation is expected 2026-12-24 09:15Z, at up to 40 repos per run.
- `type-o` failing then passing was a repo change (lockfile fix), not flakiness.
- Verdict data is already stale: pinned to 0.0.19, 0.0.20 is out (it adds `macos-arm64`; the matrix hard-codes the linux-x86_64 archive).

## 2. What works, what is broken, challenges

**Working (evidence: CI files, manifests, our own local runs):** small pure-Blood libraries with `caps: []` (wikilink, frontmatter, humanize, nfd, mrkdwn), a native `ui`+`ui.app` window on macOS (napkin, Chum, blood-launcher, pdfeditor).

**Broken / noisy:**
- Curation: one owner holds 25 of 67 entries (created 12-20..12-22). `RoiSoleil/eripgrep` is curated as Tooling but has zero `.blood` files.
- Discovery: 125 of 201 have no manifest signal and can never be probed; 19 lack metadata (`ENRICH_MAX=40`); false positives include `written-in-blood/timeline`, `jonpage0/red-letter`, `jamesward/easyracer`, `OpenAgentsInc/openagents`, and `nix-community/nur-combined` (in `ignored.json` yet still listed). `jkindrix/blood` (129★) is a different "Blood" language.
- Committed history has duplicate rows (6 rows for 3 repos); probe output is trusted by the write-scoped publish job with self-reported `head_sha`.
- Many flagship repos have **no license** (`OneNoted/*`, `vaultbase`, `Redspine`, `blood-dotenv`): do not copy.

**Challenges for us:**
- **Native macOS apps almost all ship their own `ffi` block and C/ObjC shims** (napkin, Chum, launcher, bloodfin, pdfeditor), often with mpv/PDFium/Sparkle. AGENTS.md forbids that; only `allow_ffi` on built-in `ui`/`ui.app` is approved. Others also set `allow_ffi` on `ui.desktop`/`ui.tokens`, which we have not approved.
- Nothing in the ecosystem demonstrates our block-swapping live preview; the text widgets' IME/selection behaviour is unproven by third parties.
- Pre-alpha churn (0.0.19 -> 0.0.20 in under 24 h), version skew in examples (`rune-explorer` claims 0.6.0), 1-2 day old repos, typecheck-only verdicts.

## 3. Repo-by-repo verdicts for Bloodmark

| Repo | License | Verdict | Notes |
|---|---|---|---|
| raythurman2386/blood-wikilink | MIT | **Parity reference (used)** | Fixtures ported to `core/parity_tests.blood`; found and fixed the escaped-`[[` gap. |
| raythurman2386/blood-frontmatter | MIT | **Parity reference (used)** | Found and fixed the BOM gap. Its flat key/value reader is not needed yet. |
| raythurman2386/muninn-vault-lint | MIT | Study | Lint rules (broken link, bad heading/block fragment, duplicate titles) are a backlog source. Reads any root, so it would need confining to `sandbox_notes/`. |
| Mvrxel/bloody-mrkdwn | MIT | **Vendored, test-only** | See section 4. Passes raw HTML and `javascript:` links through; CommonMark only (no tables/task lists). |
| infinitytmbots/humanize.blood | MIT | **Vendored, used** | Status bar word / reading-time text. |
| tedin7/blood-nfd | MIT (+ Unicode license) | **Vendored, used** | Accent/case-insensitive search. |
| superintelligenceco/uuid | MIT | Candidate, not taken | Only if note IDs are ever needed; check its RNG capability first. |
| infinitytmbots/bson.blood, ericfode/blood-views, OneNoted/blood-strata | MIT / MIT / none | Study | Package structure; incremental views; crash-safe journal ideas (strata has no license). |
| xxxoooxoxo/Chum (`edit.blood`, `keys.blood`) | MIT | Study | Pure text model, undo groups, key handling. Its ObjC shims are not allowed here. |
| danxvv/pdfeditor-macos (`app/keymap.blood`) | MIT | Study | `When`-scoped shortcut bindings. |
| KDB2007/project-cockpit (`fonts.blood`) | none | Study only | Font face-slot pattern (we already register Astloch). |
| inxilpro/napkin | none | Study | Smallest CI-backed `ui`+`ui.app` shape. |
| WillCraig/blood-zed, MoviaQ/blood-repl | - | Dev tools only | Credible helpers; `blood check`/`blood test` stay the authority. |
| 0xCydral/blood-anything | MIT | Not installed | `install.sh` is a curl-pipe install; needs explicit approval. |
| dracula, bloodgraph, type-o, blood-feed, blood-dotenv, markitdown-blood, vaultbase, bleedhix, Redspine | mixed | **Avoid** | Network, TLS, SQLite/native code, FFI, non-`.md` file reads, or no license. |
| farhanmansurii/bloodmark | MIT | Ignore | Unrelated JSON-to-PDF project with our name. |
| bloodc, transfusion, blood-flake, bloodier | - | Ignore/caution | Experimental compilers; Linux-only flake; `bloodier` rewrites files (never combine with `blood lint --fix` on `ui` code). |

## 4. What was changed in Bloodmark

1. **Parity audit** (`core/parity_tests.blood`, 11 tests): offsets, fences, inline code runs, CRLF, unicode, embeds, unclosed links all already matched the reference. Two real gaps found and fixed:
   - `\[[x]]` (odd backslash run) was treated as a link; now escaped (`core/wikilink.blood`).
   - Frontmatter after a UTF-8 BOM was not recognised; now a `Frontmatter` span including the BOM, and the byte-exact tiling invariant still holds (`core/note.blood`).
2. **Vendored** `humanize`, `nfd`, `mrkdwn` under `vendor/` (provenance and pins in `vendor/README.md`; AGENTS.md exception recorded; DECISIONS D8). Their own suites pass here (humanize 88, nfd 13, mrkdwn 14).
3. **Accent-insensitive search** (`core/index.blood`): ASCII fast path unchanged; otherwise `nfd.find_all`. Test: `core/index_accent_tests.blood`.
4. **Status bar word count and reading time** (`core.word_count`, `app` `State.words`, `humanize.plural`): e.g. "276 words · 2 min read" on `welcome.md`. Counted at re-render, not per frame; the active block is included once it is committed.
5. **mrkdwn as a differential oracle** (`core/oracle_tests.blood`, 5 tests, 17 constructs): `md.to_html_with(.CommonMark)` and `mrkdwn.to_html` produced identical HTML on every case, including raw HTML, nested lists, tabs, reference links, CRLF, hard breaks, autolinks, emphasis edge cases and tilde fences. On a 604 KB synthetic document: md 78 ms, mrkdwn 29 ms, identical output. It is **not** linked into the app: Bloodmark has no HTML export (writes are `.md` only), `md` already renders GFM, and mrkdwn is CommonMark-only. If an HTML export or heavy preview is ever added, mrkdwn would need sanitising and a GFM story first.

## 5. What was verified

- `blood check`: ok. `BLOOD_NO_VERDICT_CACHE=1 blood test`: **274 passed, 0 failed** (workspace incl. vendored packages).
- `blood build -o /tmp/bloodmark app.main`: ok. `scripts/smoke_rig.py`: 10/10. `--screenshots`: 15/15; `welcome.png` inspected, status bar shows the new text. `scripts/bench_gate.sh`: exit 0 (no regression).
- Not run: `smoke_rig.py --live` (needs an unlocked screen and your go-ahead).

## 6. What was not verified / caveats

- Worker findings on the other repos (stars, licenses, manifests, FFI use) come from API metadata and file reads, not from compiling them. Treat as leads. License fields marked "none" mean no LICENSE found.
- Only the five repos we vendored or ported from were cloned and run locally.
- Nothing was tested on Blood 0.0.20. awesome-blood has no macOS arm64 coverage, so its green marks say nothing about our platform.
- Word count is whitespace-based ASCII splitting (CJK text counts as few words). Reading time assumes 200 wpm.

## 7. Suggested next steps

1. Decide whether to upgrade to 0.0.20 (re-run the full gate; vendored packages pin `0.0.19` in upstream).
2. Port muninn-vault-lint's rules as an in-app "broken links / duplicate titles" panel (pure `core` over the existing index).
3. Re-check awesome-blood after its first scheduled run (2026-12-24 09:15Z).
4. If a nested-properties editor is wanted, read blood-frontmatter's flat reader as the starting point; nesting is out of its scope.
