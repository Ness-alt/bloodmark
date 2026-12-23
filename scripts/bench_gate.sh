#!/bin/sh
# Bench regression gate for core. Usage: scripts/bench_gate.sh [save]
#   save   record a fresh baseline (.blood/bench/core.jsonl; machine-specific, gitignored via .blood/)
#   (none) compare against the baseline; exit 0 = clean, 2 = confirmed regression, other non-zero = error.
# Regression rules (compiler/runner/bench.blood:649-658): heap_bytes > +1% and >= +64 B/iter (0 -> >0 always),
# buffer copies > +0.5% and >= +1/iter, peak RSS > +10% and >= +4 MiB, wall time ratio CI (3/3 passes).
set -u
BLOOD="${BLOOD:-$HOME/.blood/bin/blood}"
cd "$(dirname "$0")/.." || exit 1
if [ "${1:-}" = "save" ]; then
  exec "$BLOOD" bench core/bench.blood --samples 15 --save core
fi
if [ ! -f .blood/bench/core.jsonl ]; then
  echo "bench_gate: no baseline; run: scripts/bench_gate.sh save" >&2
  exit 3
fi
"$BLOOD" bench core/bench.blood --samples 15 --compare core
rc=$?
if [ "$rc" -eq 2 ]; then echo "bench_gate: REGRESSION" >&2; fi
exit "$rc"
