#!/usr/bin/env bash
# check-budget.sh — Are your installed Agent Skills over the discovery budget?
# 检测你安装的 Agent Skill 描述总量是否超过启动索引预算。
#
# Codex loads each skill's name + description + path into the startup context.
# That list is capped at ~2% of context (≈ 8000 chars when the window is unknown).
# Over the cap, descriptions get shortened, then skills get silently dropped —
# the model literally stops seeing them.
#
# Usage:  bash check-budget.sh            # human-readable
#         CAP=8000 bash check-budget.sh   # override the cap
# Read-only. Touches nothing.

set -euo pipefail
export CAP="${CAP:-8000}"

# Scan the common skill locations that exist on this machine.
ROOTS=(
  "$HOME/.agents/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.codex/plugins/cache"
  "$HOME/.cache/codex-runtimes"
)
export ROOTS_STR="$(printf '%s\n' "${ROOTS[@]}")"

python3 - <<'PY'
import os, re, glob
roots = [r for r in os.environ["ROOTS_STR"].splitlines() if r and os.path.isdir(r)]
CAP = int(os.environ.get("CAP", "8000"))
seen = set(); n = 0; chars = 0
for r in roots:
    for f in glob.glob(r + "/**/SKILL.md", recursive=True):
        rp = os.path.realpath(f)
        if rp in seen or not os.path.exists(rp):
            continue
        seen.add(rp); n += 1
        t = open(rp, encoding="utf-8", errors="ignore").read()[:4000]
        m = re.search(r'(?ms)^description:\s*(.*?)(?=^\w+:|\n---|\Z)', t)
        if m:
            chars += len(re.sub(r'\s+', ' ', m.group(1)).strip())
ratio = chars / max(CAP, 1)
print(f"{n} skills / {chars:,} description chars")
print(f"cap: {CAP:,} chars  ->  {ratio:.1f}x")
if ratio > 1:
    print(f"OVER BUDGET. Some skills are being hidden from the model.")
else:
    print("within budget.")
PY
