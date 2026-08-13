#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

OUT=$(./neurapt scan --json --cap 200 --hot 2 --path examples/sample-skills)
python3 - "$OUT" <<'PY'
import json,sys
d=json.loads(sys.argv[1])
assert d["skills_detected"] == 4, d
assert d["redundant_copies"] == 1, d
assert d["over_budget"] is True, d
assert d["recommend_keep_hot"] == 2, d
assert d["recommend_cold"] == 2, d
PY

./neurapt catalog --path examples/sample-skills --state-dir "$TMP/state"
test -f "$TMP/state/domain-index.md"
test -f "$TMP/state/catalog.json"

cp src/prompt_hook.py "$TMP/state/prompt_hook.py"
ORDINARY=$(printf '%s' '{"prompt":"你好"}' | python3 "$TMP/state/prompt_hook.py")
test -z "$ORDINARY"
SPECIAL=$(printf '%s' '{"prompt":"诊断 React 页面性能并选择合适的方法"}' | python3 "$TMP/state/prompt_hook.py")
printf '%s' "$SPECIAL" | grep -q 'NEURAPT CAPABILITY NAVIGATOR'
EXPLICIT=$(printf '%s' '{"prompt":"$web-performance 帮我诊断"}' | python3 "$TMP/state/prompt_hook.py")
printf '%s' "$EXPLICIT" | grep -q 'NEURAPT EXACT SKILL REQUEST'
printf '%s' "$EXPLICIT" | grep -q 'web-performance/SKILL.md'

mkdir -p "$TMP/home/.codex"
printf '%s\n' 'model = "keep-me"' > "$TMP/home/.codex/config.toml"
printf '%s\n' '{"description":"keep-me","hooks":{"UserPromptSubmit":[{"hooks":[{"type":"command","command":"/bin/keep-me"}]}]}}' > "$TMP/home/.codex/hooks.json"
HOME="$TMP/home" CODEX_HOME="$TMP/home/.codex" ./neurapt setup \
  --path examples/sample-skills --state-dir "$TMP/install" --apply-cold --yes
grep -q 'model = "keep-me"' "$TMP/home/.codex/config.toml"
grep -q '/bin/keep-me' "$TMP/home/.codex/hooks.json"
test "$(grep -c '^# >>> neurapt cold skills >>>$' "$TMP/home/.codex/config.toml")" -eq 1
HOME="$TMP/home" CODEX_HOME="$TMP/home/.codex" ./neurapt setup \
  --path examples/sample-skills --state-dir "$TMP/install" --apply-cold --yes
test "$(grep -c '^# >>> neurapt cold skills >>>$' "$TMP/home/.codex/config.toml")" -eq 1
python3 - "$TMP/home/.codex/hooks.json" <<'PY'
import json,sys
p=sys.argv[1]
d=json.load(open(p))
d["after_install"]="survive-uninstall"
open(p,"w").write(json.dumps(d))
PY
./neurapt doctor --state-dir "$TMP/install"
./neurapt uninstall --state-dir "$TMP/install"
grep -q 'keep-me' "$TMP/home/.codex/hooks.json"
grep -q '/bin/keep-me' "$TMP/home/.codex/hooks.json"
grep -q 'survive-uninstall' "$TMP/home/.codex/hooks.json"
if grep -q 'prompt_hook.py' "$TMP/home/.codex/hooks.json"; then exit 1; fi
if grep -q '^# >>> neurapt cold skills >>>$' "$TMP/home/.codex/config.toml"; then exit 1; fi
grep -q 'model = "keep-me"' "$TMP/home/.codex/config.toml"

PRIVACY_PATTERN='/Users/'"jiangpusheng"'|BEGIN (RSA|OPENSSH|EC) PRIVATE KEY|ghp_[A-Za-z0-9]+'
if rg -n "$PRIVACY_PATTERN" --glob 'README*.md' README.md README.zh-CN.md docs src neurapt; then
  echo 'privacy check failed' >&2
  exit 1
fi

echo 'OK: scan, catalog, negative/positive/exact routing, idempotent setup, doctor, rollback, privacy'
