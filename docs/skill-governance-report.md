# Skill 治理报告 · 2026-08-12

> 治理"全局 Skill 过多导致的发现与上下文开销"。本文档覆盖:**原因 → 分析 → 方案 → 执行 → 回滚 → 未尽事项**。
> 全程可回滚,备份目录:`~/skill-gov-claude-backup-20260812-003524/`

---

## 1. 原因(Why)

在用 cangjie / nuwa 高速造 skill、并大量安装插件之后,本机 Skill 数量失控,带来两类持续成本:

- **上下文开销**:Codex 启动时把每个 Skill 的 `名称 + 描述 + 路径` 放进索引,该索引**硬限制为上下文的 2%(窗口未知时最多 8000 字符)**。数量太多时,系统先截短描述,再**直接省略部分 Skill** —— 出现"skill 装了却进不了模型可见列表"。
- **发现开销**:数量越多,命中正确 skill 越难,触发边界越容易互相打架(例如 `create-plan` vs `plan-before-code`)。

**判断标准**(治理纲领):不是"这个 Skill 有没有用",而是——

> **它是否需要在多数 Session 中被自动发现?**
> 上下文税每回合都交,不管用不用。"有用但一个月用一两次"的,不该常驻索引。

---

## 2. 分析(What we found)

### 2.1 实测基线(全量,含插件)

| 指标 | 数值 |
|---|--:|
| 扫描路径实例 | 533 |
| 唯一 Skill(去重后) | ~494 |
| description 总字符 | 143,429 |
| >400 字符的描述 | 95(最长 google-docs 988、playwright 984) |
| Codex 索引上限 | ≤ 8,000 字符(约为总量的 1/18) |

**结论**:仅描述就是上限的近 18 倍,大量 Skill 必然被截断/省略。

### 2.2 字符占用分布(治理靶心)

| 来源桶 | skill 数 | 描述字符 | 占比 |
|---|--:|--:|--:|
| openai-curated 其它 | 154 | 35,438 | 24% |
| **gstack 套件** | 113 | 32,677 | **22%** |
| ★ 你自有 .agents | 87 | 29,571 | 20% |
| 其它 | 65 | 14,847 | 10% |
| data-viz 插件 | 18 | 6,816 | 4% |
| figma 插件 | 12 | 6,074 | 4% |
| runtime/bundled | 20 | 4,863 | 3% |
| adobe 插件 | 6 | 4,146 | 2% |
| ego / google-drive / build-web-apps | 19 | 8,997 | 6% |

### 2.3 关键诊断

1. **大头是插件 + gstack,不是你手装的核心 skill**。
2. **gstack 已被更强的聚焦 skill 全面替代**,且行为上长期休眠:
   - autoplan/spec/plan-* → `plan-before-code`
   - review/qa/design-review → `code-review` + `design-agent-coding-harness`
   - careful/guard/pair-agent → `multi-agent-development-orchestrator`
   - retro/context-save → `manage-session-memory` + `.remember`
   - learn/skillify → `cangjie` / `nuwa`
   - browse/scrape → `web-access` / `ego-browser` / `agent-reach`
3. **重复插件版本并存**:product-design(旧 0.1.50 / 新 0.1.52)、data-analytics(旧 0.2.6 / 新 0.2.8),新旧同时进索引。
4. **光去重 + 压描述不够**:307 个 skill 哪怕每个压到 50 字符仍 ~15k,超 8000。真正的解是**减少"被自动发现"的数量**。

---

## 3. 解决方案(Architecture)

三级治理,**禁用/冷存而非删除**(可逆优先):

```
全部已安装 Skill
   ├── 热 Skill(15–25 个)         默认全局可见
   ├── 领域包(coding/research/…)   按 config profile 或按项目软链启用
   └── 冷库                        保留源码,默认不进索引
```

**原则**:
- 可回滚:先备份 + 一键回滚脚本,禁用用 config `enabled = false`,不 rm。
- 单一源:`~/.agents/skills` 为全量库,只控制往 `.codex`/`.claude` 链接哪些。
- **不合并**:把几十个 skill 合成一个大 skill 会毁触发边界、且调用时灌更大正文 —— 禁止。
- **防复发(出生规则)**:每个新 skill(cangjie/nuwa 产出)默认进**冷库**,不自动进全局热;N 周未触发 → 降冷。

---

## 4. 本轮执行(Done · 全部可逆)

| 动作 | 效果 | 机制 |
|---|--:|---|
| 禁用重复插件旧版(product-design 0.1.50 / data-analytics 0.2.6) | −27 skill / −6,362 字符 | config `enabled=false` |
| **删除 gstack 套件** | −113 skill / −32,677 字符 / **−1.1 GB** | 摘 53 条软链 + 删 `~/.gstack`(干净 git 克隆,可重装);zmoon review 历史已归档 |
| 禁用未用插件:build-web-apps / data-viz / figma / adobe / google-drive | ≈ −47 skill / −22k 字符 | config `enabled=false`(curated + curated-remote) |

### 累计 before → after(实测)

| 指标 | 起点 | 现在 | 变化 |
|---|--:|--:|--:|
| 进索引 skill | 494 | **307** | **−187** |
| description 总字符 | 143,429 | **82,923** | **−60,506（−42%)** |
| 磁盘 | — | — | **释放 1.1 GB** |

**注**:82,923 仍 > 8,000 上限。本轮解决了"结构性冗余"(gstack + 未用插件),尚未做"分层"。

---

## 5. 回滚(Rollback)

备份根:`~/skill-gov-claude-backup-20260812-003524/`

**插件禁用**(product-design / data-analytics / build-web-apps / build-web-data-visualization / figma / google-drive / adobe):
- 把 `~/.codex/config.toml` 对应的 `enabled = false` 改回 `true`;
- 或删掉文件末尾 `# --- skill governance 2026-08-12 ---` 注释段(恢复 figma/adobe/google-drive);
- 或整份还原:`cp config.toml.before ~/.codex/config.toml`(注意会一并回退全部禁用)。

**gstack**:
```bash
git clone https://github.com/garrytan/gstack.git ~/.gstack/repos/gstack
# 还原本地状态(zmoon review 历史等):
tar xzf ~/skill-gov-claude-backup-20260812-003524/gstack-localstate.tgz -C ~
# 按需重跑 gstack 安装器重建 ~/.codex/skills/gstack-* 软链(清单见 gstack-symlinks.txt)
```

**备份清单**:
- `config.toml.before` / `config.toml.before-step2` — 两个时间点的 config 快照
- `gstack-localstate.tgz` — gstack 本地状态(含 zmoon review 历史)
- `gstack-codex-skills-dir.tgz` — `.codex/skills/gstack/` 目录残留
- `gstack-symlinks.txt` — 53 条软链清单
- `manifest-before.md` / `manifest-after.md` — 全量 skill 清单

---

## 6. 未尽事项(Next)

要真正压进 8,000 索引上限,还需(下一阶段):

1. **热/冷分层**:全局热只留 15–25 个(如 manage-session-memory / plan-before-code / design-agent-coding-harness / multi-agent-development-orchestrator / cangjie / nuwa / research / web-access / code-review / craft-high-end 等),其余按 config profile 或按项目 `.claude/skills` 软链启用。
2. **压缩自有胖描述**:`~/.agents/skills` 里 >400 字符的(playwright 984、plan-before-code 859、design-agent-coding-harness 720…)压到约 120–180 字符,触发条件放最前。
3. **继续筛 curated-remote**:gmail / notion / linear / lovable / remotion / creative-production 等未用的可继续禁用。
4. **落地出生规则**:新 skill 默认进冷库 + 定期修剪,防止复发。

## 7. 验收标准

- 新 Session 不再出现 Skill 2% 截断警告;
- 热 Skill 触发成功率 100%;领域包启用后能发现、未启用不误触发;
- 冷 Skill 源码未删;同一 Skill 在 Codex / Claude 指向同一实体;
- 对比首次响应时间与 token 消耗(A/B)。

---

*生成:2026-08-12 · 执行:Claude(Codex 沙箱无法写 home,由 Claude 落地)· 全程可回滚*
