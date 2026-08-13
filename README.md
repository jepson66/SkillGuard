<div align="center">

# Neurapt

### Adaptive Capability Intelligence for AI Agents
**让 Skill 保持冷态，在任务真正需要时唤醒正确能力。**

`Diagnose · Organize · Awaken`

</div>

```console
$ ./neurapt scan

  394 skills · 111,751/8,000 description chars (13.97x)
  ⚠ startup Skill metadata exceeds budget
  18 redundant copies · 0 dead links

  Suggested topology: 16 hot + 378 cold-on-demand
```

Neurapt 解决的不是“Skill 太多”，而是两个同时存在的问题：

1. Agent 启动时装不下所有 Skill 的 `name + description + path`；
2. 直接禁用冷 Skill 虽然省预算，却会让自然语言和 Agent 都无法发现它。

Neurapt 保留原 SkillScan 的只读预算诊断，并增加经过真实 Codex 会话验证的
**Semantic Skill Awakening（语义 Skill 唤醒）**：

```text
用户请求
  → UserPromptSubmit Hook（只注入一个导航指针）
  → 紧凑能力域索引
  → Agent 语义选择零或一个能力域
  → 读取该域的候选目录
  → 选择零或一个 Skill
  → 完整读取目标 SKILL.md
```

它不是关键词分发器，也不会把全部冷 Skill 元数据再次塞回首屏。

## 30 秒诊断

```bash
git clone https://github.com/jepson66/Neurapt.git
cd Neurapt
./neurapt scan
```

无需安装依赖，仅需 Python 3。`scan` 是只读操作。

```bash
./neurapt scan --path examples/sample-skills
./neurapt scan --json
./neurapt scan --fail-over-budget
```

## 生成能力索引（只读）

```bash
./neurapt catalog
```

默认读取 `~/.agents/skills`、`~/.claude/skills` 和 `~/.codex/skills`，输出到
`~/.agents/neurapt`。索引只保存名称、description 和路径，不复制 `SKILL.md` 正文。

## 安装语义唤醒 Hook

```bash
./neurapt setup
./neurapt doctor
```

默认 `setup`：

- 先备份 `~/.codex/hooks.json` 和 `~/.codex/config.toml`；
- 生成本机能力域索引；
- 将 Neurapt Hook **合并**进现有 Hook，不覆盖其他 Hook；
- 不自动禁用任何 Skill。

要把扫描到的 Skill 明确设置为冷 Skill，必须同时写出两个开关：

```bash
./neurapt setup --path ~/.agents/skill-library --apply-cold --yes
```

这会在 `config.toml` 中追加带边界标记的 `enabled=false` 条目。请先根据实际频率
保留一组热 Skill；不要无脑冷却全部 Skill。

## 显式调用与自然语言发现

- 自然语言：Hook 让 Agent 逐层发现能力域和冷 Skill；
- `$skill-name`：Neurapt 对精确名称直接返回目标 `SKILL.md` 路径；
- 无匹配：Agent 继续普通任务，不强行使用 Skill；
- “你好”等普通负例：Hook 不注入导航上下文。

所以，`enabled=false` 不再等同于“永久坟墓”，前提是 Neurapt Hook 正常、索引有效，
并且宿主允许 Agent 读取索引中的本地路径。

## 回滚

```bash
./neurapt uninstall
```

只移除 Neurapt 自己的 Hook 和配置块，保留安装后用户新增的内容。每次安装还有独立
时间戳应急备份，状态目录会保留，便于审计。

## 验证

```bash
./tests/test.sh
```

测试覆盖预算扫描、普通负例、专业正例、`$skill-name` 精确命中、路径解析、安装幂等、
既有 Hook 保留、首次状态回滚和隐私扫描。

真实 Codex `0.147.0` 对照实验确认：约 130 个 Skill 全量启用时仍出现
`Skill descriptions were shortened to fit the skills context budget`；采用热 Skill 精简、
冷 Skill 禁用和 Neurapt 渐进发现后，警告消失，并在全新自然语言会话中自动找到并
完整读取 `product-strategy/SKILL.md`。

## 边界

- Neurapt 不替代 Agent 的语义判断；它提供有限、逐层的能力地图。
- 宿主必须支持 `UserPromptSubmit` Hook；不支持 Hook 的 Agent 只能手动读取索引。
- `8,000` 是上下文未知时的保守预算基线；不同宿主和版本可能变化。
- `scan` 估算元数据压力，不声称精确等于 token 数或启动延迟。
- 自动领域分类是启发式初稿；关键 Skill 可保留为热 Skill。

## 文件结构

| 路径 | 作用 |
|---|---|
| `neurapt` | 统一 CLI |
| `src/neurapt.py` | 扫描、建索引、安装、诊断和回滚 |
| `src/prompt_hook.py` | 渐进发现与 `$skill-name` 精确入口 |
| `scripts/skill-audit.sh` | 旧版详细只读审计，兼容保留 |
| `docs/implementation-brief.md` | 实现边界和验收合同 |
| `docs/skill-governance-report.md` | 原始问题调查与治理记录 |
| `tests/test.sh` | 可重复的正反、幂等和回滚测试 |

---

**Neurapt — Keep skills cold. Awaken the right capability when intent demands it.**

MIT licensed.
