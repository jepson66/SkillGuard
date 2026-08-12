<div align="center">

# Agent Skill Governance

**You installed 394 AI skills. Your agent can't see 90% of them.**
**装了 394 个 AI 技能,90% 它根本看不见。**

![cover](assets/cover.png)

*A real experiment on skill/plugin bloat in Codex & Claude Code — and a reproducible, reversible fix.*
*一次关于 Codex / Claude Code 技能臃肿的真实实测,以及一套可复现、可回滚的治理方法。*

</div>

---

## TL;DR

More skills ≠ a smarter agent. Past a hidden budget line, **each new skill you install pushes another one out of the model's sight**.

- Agents load every skill's **name + description + path** into the startup context so the model knows what it can do.
- That list is **hard-capped at ~2% of context (≈ 8,000 chars when the window is unknown)**.
- Over the cap, the system first **shortens** descriptions, then **silently drops** skills.
- On my machine: **394 skills / 111,751 description chars = 14× the cap.** Most skills were invisible to the model.

技能装得越多,agent 不会更强。过了一条隐藏的预算线,**你每多装一个技能,就把另一个挤出模型的视野**。机制、数据、修法都在下面。

---

## The moment it broke

My terminal had been flashing this yellow warning for a while. I ignored it:

命令行早就在闪这段黄色警告,我一直没当回事:

![warning](assets/warning-2percent.png)

> Skill descriptions were shortened to fit the 2% skills context budget. Codex can still see every skill, but some descriptions are shorter. **Disable unused skills or plugins to leave more room for the rest.**

Then, during an unrelated cross-session-memory test, a brand-new session that only had to reply `OK` burned **~16.9k tokens**, and the warning escalated from "shortened" to:

后来在一次跨会话记忆测试里,一个只需回 `OK` 的全新会话烧掉约 **1.69 万 token**,警告从"压缩"升级成:

> **Exceeded skills context budget of 2%. All skill descriptions were removed and 1 additional skill was not included in the model-visible skills list.**

The memory file was only 3 KB. It wasn't the cause. The cause was: too many skills.

---

## Check your own machine (30 seconds)

```bash
bash scripts/check-budget.sh
```

Sums every installed skill's description and compares it to the ~8,000-char cap.

```
394 skills / 111,751 description chars
cap: 8,000 chars  ->  14.0x
OVER BUDGET. Some skills are being hidden from the model.
```

**Any ratio > 1 means skills are being hidden.** For the full picture (per-source breakdown, duplicate versions, fat descriptions, dead symlinks) run `scripts/skill-audit.sh`.

---

## The fix — 4 steps, fully reversible

**Step 0 · Back up.** Copy your skills dirs and `~/.codex/config.toml`. Everything below is *move* and *disable*, never *delete*.

**Step 1 · Drop whole packs you don't use.** My first cut was a 100+ skill suite I'd already replaced with a few focused skills and hadn't triggered in a month. −22% instantly. Test: *has this pack been hit by the agent in the last month?*

**Step 2 · Dedupe & disable cold plugins.** Same plugin installed as two versions; packs you never use (design-to-code, data-viz…) → `enabled = false` in config.

**Step 3 · Tier it. This is the actual fix.** Deleting isn't enough — with enough skills you still blow 8,000. The move is to **empty the scanned dir down to the ones you actually use**:

- **Hot (15–25):** high-frequency, or skills with no hard trigger signal (e.g. a design-token skill) → stay in the scanned dir, always visible.
- **Cold (everything else):** moved to a dir that is **not scanned**. Source still there, just not paying startup budget every session.

> ⚠️ Pitfall: `enabled=false` is a **permanent grave** — a disabled skill is neither discoverable nor recoverable in-session. Skills you might use again go to **cold storage**, not `false`.

**Step 4 · Load on demand.** Cold skills are recalled by **hard scene signals** (file type, tech stack, task phase), not fragile keyword matching. Drop in a `.epub` → the book-extraction skill fires; say "the page is janky" inside a React repo → the performance skill fires.

---

## Verify

```bash
codex -a never exec --ephemeral -s read-only -C ~ --json 'reply READY' 2>&1 | grep -i "budget\|Exceeded"
```

- Still `Exceeded ... All skill descriptions were removed` → not there yet, keep trimming.
- Only `descriptions were shortened ... can still see every skill`, or nothing → **done.**

After governance: 394 → 16 hot + cold-on-demand. The catastrophic "descriptions removed / skill hidden" warning was gone across repeated fresh sessions.

---

## Honest limits

- **Confirmed:** the catastrophic warning is gone, skills are discoverable again, ~1.1 GB freed.
- **Not proven:** exact token savings and latency. Startup context also carries system prompts, tool defs, plugins, and the model's own reasoning — you can't attribute all of it to skills. Governance removed the *hard failure* (hidden skills); the efficiency number needs more samples before I'll claim it.

---

## Contents

| Path | What |
|---|---|
| `scripts/check-budget.sh` | 30-second "am I over budget?" check |
| `scripts/skill-audit.sh` | full audit: per-source breakdown, dupes, fat descriptions, dead links |
| `docs/skill-governance-report.md` | the full write-up: cause → analysis → plan → execution → rollback |

---

## Why this matters

The first engineering problem of the agent era isn't *adding* capability to a model. It's **governing which capability the model can actually see.**

Agent 时代的第一个工程问题,不是给模型加能力,而是**管理模型看得见哪些能力**。

---

*Real experiment on my own Codex + Claude Code setup, 2026-08. MIT licensed — take the scripts, run them, tell me what your ratio is.*
