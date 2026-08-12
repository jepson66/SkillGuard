#!/usr/bin/env bash
# Smoke test: run SkillGuard against the bundled sample skills and check the numbers.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=$(CAP=200 HOT=2 ./skillguard scan --json --path examples/sample-skills)
python3 - "$OUT" <<'PY'
import json,sys
d=json.loads(sys.argv[1])
assert d["skills_detected"]==4, d
assert d["redundant_copies"]==1, d          # book-extractor installed twice
assert d["over_budget"] is True, d
assert d["recommend_keep_hot"]==2, d
assert d["recommend_archive_cold"]==2, d
print("OK: all assertions passed")
PY
