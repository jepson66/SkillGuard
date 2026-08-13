<div align="center">

# Neurapt

**Adaptive capability intelligence for AI agents**

Keep skills cold. Awaken the right capability when intent demands it.

[简体中文](README.zh-CN.md) · English

</div>

## Overview

Neurapt is a dependency-free CLI and prompt-hook toolkit for managing large
AI-agent Skill libraries. It measures startup metadata pressure, builds compact
capability catalogs, and lets an agent progressively discover a cold Skill
without loading every Skill description into the initial context.

> [!IMPORTANT]
> Neurapt is currently a **governance tool (CLI + hook), not a standard Agent
> Skill**. The repository does not install itself as a `SKILL.md` workflow.

### The problem

Agent hosts commonly expose each installed Skill's `name`, `description`, and
path at session startup. A large library can exceed the host's Skill-context
budget, causing descriptions to be shortened or Skills to disappear from the
model-visible list. Simply setting cold Skills to `enabled=false` reduces the
startup cost, but also removes native discovery.

### The approach

```text
User request
  -> UserPromptSubmit hook injects one navigation pointer
  -> Agent reads a compact capability index
  -> Agent selects zero or one capability domain semantically
  -> Agent reads that domain's catalog
  -> Agent selects zero or one Skill
  -> Agent reads the selected SKILL.md in full
```

Neurapt calls this **Semantic Skill Awakening**. It is progressive disclosure,
not keyword-only dispatch, and it does not put the full cold catalog back into
the startup prompt.

## Features

- Read-only Skill metadata budget analysis
- Duplicate-name and dead-link detection
- Hot/cold topology recommendations
- Local capability-domain catalog generation
- Natural-language discovery through a `UserPromptSubmit` hook
- Exact `$skill-name` lookup for indexed cold Skills
- Backup-first, idempotent setup
- Bounded configuration edits and surgical uninstall
- JSON output and CI-friendly budget failure mode
- Python standard library only

## Requirements

- Python 3.9 or newer
- A Unix-like shell for the `./neurapt` launcher
- Codex with `UserPromptSubmit` hook support for automatic discovery
- Read access to the indexed `SKILL.md` files

`scan` and `catalog` can still be used when the host does not support hooks.

## Quick start

```bash
git clone https://github.com/jepson66/Neurapt.git
cd Neurapt

# Read-only: inspect the default Skill locations.
./neurapt scan

# Read-only: build local capability catalogs.
./neurapt catalog

# Install the hook without disabling any Skill.
./neurapt setup
./neurapt doctor
```

Default Skill roots:

- `~/.agents/skills`
- `~/.claude/skills`
- `~/.codex/skills`

Default state directory: `~/.agents/neurapt`.

## Commands

### Scan

```bash
./neurapt scan
./neurapt scan --json
./neurapt scan --path examples/sample-skills
./neurapt scan --fail-over-budget
./neurapt scan --cap 8000 --hot 16
```

`scan` never changes files. The default `8,000`-character threshold is a
conservative baseline for hosts whose context window is unknown; it is not a
universal token limit.

### Build catalogs

```bash
./neurapt catalog
./neurapt catalog --path /path/to/skill-library
./neurapt catalog --state-dir /path/to/neurapt-state
```

Generated catalogs contain Skill names, descriptions, and local paths. They do
not copy the bodies of private `SKILL.md` files.

### Install the discovery hook

```bash
./neurapt setup
./neurapt doctor
```

By default, `setup`:

1. backs up existing Codex hook and configuration files;
2. builds local capability catalogs;
3. merges the Neurapt hook with existing hooks; and
4. leaves every Skill's enabled state unchanged.

### Mark a reviewed directory as cold

```bash
./neurapt setup \
  --path ~/.agents/skill-library \
  --apply-cold \
  --yes
```

This is the only mode that appends `enabled=false` entries. It requires an
explicit `--path`, `--apply-cold`, and `--yes` together. Review the directory and
keep frequently used Skills hot before running it.

### Uninstall

```bash
./neurapt uninstall
```

Uninstall removes only Neurapt-owned hook and configuration blocks. Other hooks
and configuration added before or after installation are preserved. Timestamped
backups remain in the state directory for emergency recovery.

## Safety model

| Command | Reads Skill metadata | Writes Neurapt state | Writes host config |
|---|:---:|:---:|:---:|
| `scan` | Yes | No | No |
| `catalog` | Yes | Yes | No |
| `setup` | Yes | Yes | Hook only |
| `setup --apply-cold --yes` | Yes | Yes | Hook and bounded cold-Skill block |
| `doctor` | Yes | No | No |
| `uninstall` | No | Yes | Removes Neurapt-owned entries only |

Neurapt runs locally and does not upload Skill files or catalogs.

## Verification

```bash
./tests/test.sh
```

The test suite covers:

- budget and duplicate analysis;
- ordinary-prompt negative routing;
- specialized-prompt positive routing;
- exact `$skill-name` lookup;
- catalog path integrity;
- idempotent setup;
- preservation of existing and post-install hooks;
- bounded uninstall; and
- repository privacy checks.

In a controlled Codex CLI `0.147.0` comparison, exposing roughly 130 Skills
natively still produced the Skill-context-budget warning. A hot/cold setup with
progressive discovery removed that warning, and a fresh natural-language session
successfully selected and read a cold `product-strategy/SKILL.md`. Exact token or
latency savings were not established by that experiment.

## Limitations

- Automatic awakening requires host support for `UserPromptSubmit` hooks.
- Domain classification is heuristic and should be reviewed for critical Skills.
- Neurapt provides a capability map; the agent still makes the semantic choice.
- A disabled Skill is not natively discoverable. Discovery depends on a working
  Neurapt hook, valid catalogs, and readable local paths.
- The scanner estimates metadata pressure; it does not measure the host's exact
  token accounting or end-to-end latency.
- Codex is the currently tested automatic-hook host. Other agents may use the
  generated index manually, but automatic integration is not yet verified.

## Project structure

| Path | Purpose |
|---|---|
| `neurapt` | Unified command-line launcher |
| `src/neurapt.py` | Scan, catalog, setup, doctor, and uninstall logic |
| `src/prompt_hook.py` | Progressive discovery and exact-name entry point |
| `scripts/skill-audit.sh` | Compatibility-preserved detailed read-only audit |
| `docs/implementation-brief.md` | Implementation boundaries and acceptance contract |
| `docs/skill-governance-report.md` | Original investigation and governance record |
| `examples/sample-skills/` | Safe sample library for local testing |
| `tests/test.sh` | Reproducible positive, negative, and rollback tests |

## Contributing

Issues and pull requests are welcome. Please include a reproducible fixture or
test when changing discovery, configuration, or rollback behavior. Never attach
private Skill libraries, prompts, credentials, or generated catalogs containing
sensitive local paths.

## License

[MIT](LICENSE) © 2026 jepson jiang
