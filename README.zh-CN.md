<div align="center">

# Neurapt

**面向 AI Agent 的自适应能力智能治理工具**

让 Skill 保持冷态，在任务真正需要时唤醒正确能力。

简体中文 · [English](README.md)

</div>

## 项目简介

Neurapt 是一个零第三方依赖的 CLI 与 Prompt Hook 工具集，用于治理规模较大的
AI Agent Skill 库。它可以测量启动阶段的 Skill 元数据压力、生成紧凑的能力目录，
并让 Agent 在不把所有 Skill description 塞进初始上下文的情况下，逐层发现冷 Skill。

> [!IMPORTANT]
> Neurapt 当前是一个**治理工具（CLI + Hook），不是标准 Agent Skill**。本仓库不会把
> 自己作为 `SKILL.md` 工作流安装。

### 要解决的问题

Agent 宿主通常会在会话启动时暴露每个 Skill 的 `name`、`description` 和路径。
当 Skill 库过大时，这些元数据可能超过宿主的 Skill 上下文预算，导致 description
被压缩，甚至部分 Skill 从模型可见列表中消失。直接把冷 Skill 设置成
`enabled=false` 虽然能降低启动成本，却也会失去原生发现能力。

### 解决思路

```text
用户请求
  -> UserPromptSubmit Hook 只注入一个导航指针
  -> Agent 读取紧凑能力域索引
  -> Agent 语义选择零或一个能力域
  -> Agent 读取该能力域的目录
  -> Agent 选择零或一个 Skill
  -> Agent 完整读取目标 SKILL.md
```

Neurapt 把这一机制称为 **Semantic Skill Awakening（语义 Skill 唤醒）**。它采用
渐进式披露，而不是只靠关键词分发，也不会把完整冷库目录重新塞回初始 Prompt。

## 功能

- 只读分析 Skill 元数据预算
- 检测重名 Skill 和失效链接
- 给出热/冷 Skill 拓扑建议
- 生成本地能力域目录
- 通过 `UserPromptSubmit` Hook 支持自然语言发现
- 使用 `$skill-name` 精确查找已索引的冷 Skill
- 安装前备份，重复执行保持幂等
- 有边界的配置修改和精确卸载
- 支持 JSON 输出和 CI 预算门禁
- 只使用 Python 标准库

## 环境要求

- Python 3.9 或更高版本
- 使用 `./neurapt` 启动器时需要类 Unix Shell
- 自动发现需要 Codex 支持 `UserPromptSubmit` Hook
- Agent 对索引中的 `SKILL.md` 文件具有读取权限

即使宿主不支持 Hook，仍可使用 `scan` 和 `catalog`。

## 快速开始

```bash
git clone https://github.com/jepson66/Neurapt.git
cd Neurapt

# 只读：检查默认 Skill 目录。
./neurapt scan

# 只读源文件：生成本地能力目录。
./neurapt catalog

# 安装 Hook，但不禁用任何 Skill。
./neurapt setup
./neurapt doctor
```

默认 Skill 根目录：

- `~/.agents/skills`
- `~/.claude/skills`
- `~/.codex/skills`

默认状态目录：`~/.agents/neurapt`。

## 命令说明

### 扫描

```bash
./neurapt scan
./neurapt scan --json
./neurapt scan --path examples/sample-skills
./neurapt scan --fail-over-budget
./neurapt scan --cap 8000 --hot 16
```

`scan` 不会修改任何文件。默认的 `8,000` 字符阈值是宿主上下文未知时采用的保守
基线，不是所有宿主通用的 token 上限。

### 生成能力目录

```bash
./neurapt catalog
./neurapt catalog --path /path/to/skill-library
./neurapt catalog --state-dir /path/to/neurapt-state
```

生成的目录只包含 Skill 名称、description 和本地路径，不会复制私人 `SKILL.md`
的正文。

### 安装发现 Hook

```bash
./neurapt setup
./neurapt doctor
```

默认情况下，`setup` 会：

1. 备份现有 Codex Hook 和配置文件；
2. 生成本地能力目录；
3. 把 Neurapt Hook 合并到已有 Hook 中；
4. 不改变任何 Skill 的启用状态。

### 把审阅过的目录设置为冷 Skill

```bash
./neurapt setup \
  --path ~/.agents/skill-library \
  --apply-cold \
  --yes
```

只有这个模式会追加 `enabled=false` 配置。必须同时显式提供 `--path`、
`--apply-cold` 和 `--yes`。执行前应审阅目标目录，并把高频 Skill 保留在热库。

### 卸载

```bash
./neurapt uninstall
```

卸载只移除 Neurapt 自己的 Hook 和配置块。安装前已有或安装后新增的其他 Hook 与
配置会被保留。带时间戳的备份仍保存在状态目录中，可用于紧急恢复。

## 安全模型

| 命令 | 读取 Skill 元数据 | 写入 Neurapt 状态 | 写入宿主配置 |
|---|:---:|:---:|:---:|
| `scan` | 是 | 否 | 否 |
| `catalog` | 是 | 是 | 否 |
| `setup` | 是 | 是 | 只写 Hook |
| `setup --apply-cold --yes` | 是 | 是 | Hook 和有边界的冷 Skill 配置块 |
| `doctor` | 是 | 否 | 否 |
| `uninstall` | 否 | 是 | 只移除 Neurapt 自己的配置 |

Neurapt 完全在本机运行，不会上传 Skill 文件或生成的能力目录。

## 验证

```bash
./tests/test.sh
```

测试覆盖：

- 预算和重复项分析；
- 普通请求负例；
- 专业请求正例；
- `$skill-name` 精确命中；
- 能力目录路径完整性；
- 重复安装幂等；
- 保留安装前和安装后新增的 Hook；
- 有边界的卸载；
- 仓库隐私检查。

在 Codex CLI `0.147.0` 受控对照实验中，原生暴露约 130 个 Skill 时仍会出现
Skill 上下文预算警告。采用热/冷分层和渐进发现后，警告消失；新的自然语言会话也
成功选择并完整读取了冷库中的 `product-strategy/SKILL.md`。该实验没有证明精确的
token 或延迟收益。

## 已知边界

- 自动唤醒依赖宿主支持 `UserPromptSubmit` Hook。
- 能力域分类采用启发式规则，关键 Skill 应由用户审阅。
- Neurapt 提供能力地图，最终语义选择仍由 Agent 完成。
- 被禁用的 Skill 不具备原生发现能力；发现依赖 Hook 正常、目录有效且路径可读。
- 扫描器估算的是元数据压力，不等于宿主的精确 token 统计或端到端延迟。
- 当前只在 Codex 验证了自动 Hook 链路。其他 Agent 可以手工使用生成的索引，但尚未
  验证自动集成。

## 项目结构

| 路径 | 用途 |
|---|---|
| `neurapt` | 统一命令行入口 |
| `src/neurapt.py` | 扫描、建目录、安装、诊断和卸载逻辑 |
| `src/prompt_hook.py` | 渐进发现和精确名称入口 |
| `scripts/skill-audit.sh` | 为兼容保留的详细只读审计脚本 |
| `docs/implementation-brief.md` | 实现边界和验收合同 |
| `docs/skill-governance-report.md` | 原始问题调查与治理记录 |
| `examples/sample-skills/` | 用于本地测试的安全样例库 |
| `tests/test.sh` | 可重复执行的正例、负例和回滚测试 |

## 参与贡献

欢迎提交 Issue 和 Pull Request。修改发现、配置或回滚逻辑时，请同时提供可复现样例
或测试。不要上传私人 Skill 库、Prompt、凭据，或包含敏感本地路径的生成目录。

## 许可证

[MIT](LICENSE) © 2026 jepson jiang
