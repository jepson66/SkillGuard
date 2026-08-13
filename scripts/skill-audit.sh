#!/usr/bin/env bash
# Neurapt detailed audit — 检测"全局 Skill 过多导致的发现与上下文开销"
# 只读、不改任何文件。扫全部来源 → 量化索引占用 → 标出治理靶心。
#
# 用法:
#   bash skill-audit.sh                 # 人类可读报告
#   bash skill-audit.sh --json          # 机器可读(给 agent/CI 用)
#   INDEX_CAP=8000 bash skill-audit.sh  # 自定义索引上限(默认 8000 字符)
#
# 依赖:python3(仅标准库)

set -euo pipefail
MODE="${1:-report}"
export INDEX_CAP="${INDEX_CAP:-8000}"   # Codex 启动索引硬顶:上下文 2%,窗口未知时约 8000 字符

# 扫描根(存在才扫);可按需增删
ROOTS=(
  "$HOME/.agents/skills"
  "$HOME/.claude/skills"
  "$HOME/.codex/skills"
  "$HOME/.codex/plugins/cache"
  "$HOME/.cache/codex-runtimes"
  "$HOME/.gstack"
  "$HOME/Applications"
)
export SKILL_ROOTS="$(printf '%s\n' "${ROOTS[@]}")"
export AUDIT_MODE="$MODE"

python3 - <<'PY'
import os, re, glob, json, collections

roots = [r for r in os.environ["SKILL_ROOTS"].splitlines() if r and os.path.isdir(r)]
CAP   = int(os.environ.get("INDEX_CAP", "8000"))
MODE  = os.environ.get("AUDIT_MODE", "report")

def desc_of(path):
    try:
        t = open(path, encoding="utf-8", errors="ignore").read()[:4000]
    except Exception:
        return None, "read-error"
    m = re.search(r'(?ms)^description:\s*(.*?)(?=^\w+:\s|\n---|\Z)', t)
    if not m:
        return "", "no-description"
    return re.sub(r'\s+', ' ', m.group(1)).strip(), None

def name_of(path):
    # frontmatter name 优先，否则用目录名
    try:
        t = open(path, encoding="utf-8", errors="ignore").read()[:2000]
        m = re.search(r'(?m)^name:\s*(.+)$', t)
        if m: return m.group(1).strip()
    except Exception:
        pass
    return os.path.basename(os.path.dirname(path))

def bucket(p):
    pl = p.lower()
    if "/.gstack/" in pl or "gstack" in pl: return "gstack"
    if "app-69312da8" in p or "/adobe" in pl: return "adobe"
    if "/figma" in pl: return "figma"
    if "google-drive" in pl or "/gmail" in pl: return "google/gmail"
    if "build-web-data-visualization" in pl: return "data-viz"
    if "build-web-apps" in pl: return "build-web-apps"
    if "/.agents/skills/" in p: return "★ 自有 .agents"
    if "curated-remote" in pl: return "curated-remote 其它"
    if "openai-curated" in pl: return "openai-curated 其它"
    if "primary-runtime" in pl or "openai-bundled" in pl: return "runtime/bundled"
    if "/ego" in pl: return "ego.app"
    return "其它"

# 收集(按 realpath 去重；记录失效软链)
seen = {}                 # realpath -> record
broken_symlinks = []
dup_names = collections.defaultdict(list)   # name -> [realpaths]
for r in roots:
    for f in glob.glob(r + "/**/SKILL.md", recursive=True):
        # 失效软链检测
        if os.path.islink(os.path.dirname(f)) and not os.path.exists(f):
            broken_symlinks.append(f); continue
        rp = os.path.realpath(f)
        if not os.path.exists(rp):
            broken_symlinks.append(f); continue
        if rp in seen: continue
        d, err = desc_of(rp)
        nm = name_of(rp)
        seen[rp] = {"name": nm, "path": rp, "chars": len(d) if d else 0,
                    "bucket": bucket(rp), "issue": err}
        dup_names[nm].append(rp)

records = list(seen.values())
total_chars = sum(r["chars"] for r in records)
n = len(records)
over400 = sorted([r for r in records if r["chars"] > 400], key=lambda r: -r["chars"])
nodesc  = [r for r in records if r["issue"] == "no-description"]
dups    = {k: v for k, v in dup_names.items() if len(v) > 1}

# 按桶聚合
bx = collections.Counter(); bc = collections.Counter()
for r in records:
    bx[r["bucket"]] += r["chars"]; bc[r["bucket"]] += 1

if MODE == "--json":
    print(json.dumps({
        "unique_skills": n,
        "description_chars": total_chars,
        "index_cap": CAP,
        "over_cap": total_chars > CAP,
        "over_cap_ratio": round(total_chars / CAP, 1),
        "descriptions_over_400": len(over400),
        "no_description": len(nodesc),
        "duplicate_names": {k: v for k, v in dups.items()},
        "broken_symlinks": broken_symlinks,
        "by_bucket": [{"bucket": b, "skills": bc[b], "chars": c,
                       "pct": round(c*100/max(total_chars,1))} for b, c in bx.most_common()],
        "fattest": [{"name": r["name"], "chars": r["chars"], "path": r["path"]} for r in over400[:20]],
    }, ensure_ascii=False, indent=2))
else:
    print("="*66)
    print("  Skill 上下文/发现开销检测")
    print("="*66)
    print(f"  唯一 Skill(去重)   : {n}")
    print(f"  description 总字符  : {total_chars:,}")
    print(f"  索引上限(INDEX_CAP): {CAP:,}")
    ratio = total_chars / max(CAP,1)
    flag = "❌ 超限" if total_chars > CAP else "✅ 在限内"
    print(f"  占用 vs 上限        : {ratio:.1f}×   {flag}")
    if total_chars > CAP:
        print(f"  → 约 {max(0, n - CAP*n//max(total_chars,1))} 个 Skill 会被截断/省略,进不了模型可见列表")
    print()
    print("  【字符占用分布 · 治理靶心】")
    print(f"  {'来源桶':<20}{'skill':>6}{'字符':>9}{'占比':>6}")
    for b, c in bx.most_common():
        print(f"  {b:<20}{bc[b]:>6}{c:>9,}{c*100//max(total_chars,1):>5}%")
    print()
    print(f"  【胖描述 >400 字符】 共 {len(over400)} 个(压缩收益最大,建议压到 120–180)")
    for r in over400[:12]:
        print(f"    {r['chars']:>4}  {r['name']}")
    if len(over400) > 12: print(f"    … 还有 {len(over400)-12} 个")
    print()
    if dups:
        print(f"  【重名/重复 Skill】 共 {len(dups)} 组(优先去重)")
        for k, v in list(dups.items())[:10]:
            print(f"    {k}  ×{len(v)}")
    if nodesc:
        print(f"\n  【缺 description】 {len(nodesc)} 个(不会被发现,应补或删)")
    if broken_symlinks:
        print(f"\n  【失效软链】 {len(broken_symlinks)} 个(残留,应清理)")
        for b in broken_symlinks[:8]: print(f"    {b}")
    print()
    print("  【建议动作】按收益排序")
    print("   1. 禁用占比最大且不用的整包(config enabled=false,不删)")
    print("   2. 清理失效软链 / 重复版本")
    print("   3. 压缩 >400 字符描述")
    print("   4. 仍超限 → 热/冷分层:全局热只留 15–25 个,其余按 profile/项目启用")
    print("="*66)
PY
