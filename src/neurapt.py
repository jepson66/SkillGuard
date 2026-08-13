#!/usr/bin/env python3
"""Neurapt: budget diagnosis and progressive Skill discovery."""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import sys
import uuid
from typing import Iterable

DEFAULT_CAP = 8000
DEFAULT_HOT = 16
CONFIG_BEGIN = "# >>> neurapt cold skills >>>"
CONFIG_END = "# <<< neurapt cold skills <<<"

DOMAIN_RULES = {
    "agent-workflow": ("agent", "skill", "prompt", "memory", "plan", "orchestrat", "workflow"),
    "research-access": ("search", "research", "browser", "web", "crawl", "fetch"),
    "research-content": ("book", "video", "audio", "epub", "pdf", "transcript", "content"),
    "product": ("product", "pricing", "customer", "market", "launch", "retention", "strategy"),
    "frontend-design": ("design", "ui", "ux", "visual", "poster", "image", "brand"),
    "frontend-engineering": ("react", "next", "frontend", "animation", "performance", "webapp"),
    "code-quality": ("debug", "test", "code", "architecture", "domain", "merge", "prototype"),
    "data-documents": ("data", "spreadsheet", "excel", "document", "slides", "report", "chart"),
    "platform-cloud": ("cloud", "deploy", "vercel", "supabase", "github", "api", "database"),
    "other": (),
}


def default_skill_roots() -> list[pathlib.Path]:
    home = pathlib.Path.home()
    return [home / ".agents/skills", home / ".claude/skills", home / ".codex/skills"]


def default_scan_roots() -> list[pathlib.Path]:
    home = pathlib.Path.home()
    return default_skill_roots() + [
        home / ".codex/plugins/cache", home / ".cache/codex-runtimes",
    ]


def default_state() -> pathlib.Path:
    return pathlib.Path(os.environ.get("NEURAPT_HOME", pathlib.Path.home() / ".agents/neurapt"))


def frontmatter(path: pathlib.Path) -> tuple[str, str]:
    try:
        raw = path.read_text(encoding="utf-8", errors="ignore")[:16000]
    except OSError:
        return path.parent.name, ""
    front = raw.split("---", 2)[1] if raw.startswith("---") and raw.count("---") >= 2 else raw[:4000]
    name_match = re.search(r"(?m)^name:\s*[\"']?([^\n\"']+)", front)
    desc_match = re.search(r"(?ms)^description:\s*(.*?)(?=\n[a-zA-Z_-]+:\s*|\Z)", front)
    name = name_match.group(1).strip() if name_match else path.parent.name
    desc = desc_match.group(1).strip().strip("\"'") if desc_match else ""
    return name, re.sub(r"\s+", " ", desc).strip()


def discover(roots: Iterable[pathlib.Path]) -> tuple[list[dict], list[str]]:
    records: dict[str, dict] = {}
    broken: list[str] = []
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("SKILL.md"):
            try:
                real = path.resolve(strict=True)
            except OSError:
                broken.append(str(path))
                continue
            key = str(real)
            if key in records:
                continue
            name, desc = frontmatter(real)
            records[key] = {"name": name, "description": desc, "path": key, "chars": len(desc)}
    return sorted(records.values(), key=lambda x: (x["name"].lower(), x["path"])), broken


def classify(item: dict) -> str:
    hay = (item["name"] + " " + item["description"]).lower()
    scores = {domain: sum(1 for word in words if word in hay) for domain, words in DOMAIN_RULES.items()}
    best = max((domain for domain in scores if domain != "other"), key=lambda d: scores[d])
    return best if scores[best] else "other"


def write_catalog(records: list[dict], state: pathlib.Path) -> dict[str, list[dict]]:
    domains = state / "domains"
    domains.mkdir(parents=True, exist_ok=True)
    for old in domains.glob("*.md"):
        old.unlink()
    grouped: dict[str, list[dict]] = collections.defaultdict(list)
    for item in records:
        grouped[classify(item)].append(item)
    index = [
        "# Neurapt capability index", "",
        "Choose zero or one capability domain semantically. If none fits, continue without a Skill.",
        "Read only that domain catalog, choose at most one candidate using its complete description,",
        "then read the selected `SKILL.md` completely. Do not select by keyword alone.", "",
    ]
    for domain in sorted(grouped):
        target = domains / f"{domain}.md"
        index.append(f"- `{domain}` — {len(grouped[domain])} Skills. Catalog: `{target}`")
        rows = [
            f"# {domain} Skill catalog", "",
            "Choose zero or one Skill. Negative boundaries in descriptions override similarity.", "",
        ]
        for item in grouped[domain]:
            rows += [f"## `{item['name']}`", "", f"- Path: `{item['path']}`", f"- Description: {item['description'] or '(missing)'}", ""]
        target.write_text("\n".join(rows), encoding="utf-8")
    (state / "domain-index.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    (state / "catalog.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    return grouped


def hook_source() -> pathlib.Path:
    return pathlib.Path(__file__).with_name("prompt_hook.py")


def hook_config(state: pathlib.Path) -> dict:
    return {"hooks": {"UserPromptSubmit": [{"hooks": [{
            "type": "command",
            "command": f"/usr/bin/python3 {state / 'prompt_hook.py'}",
            "timeout": 5,
            "statusMessage": "Neurapt: checking capability domains",
            "additionalContextLimit": 2500,
        }]}]}}


def is_neurapt_hook(entry: object) -> bool:
    if not isinstance(entry, dict):
        return False
    hooks = entry.get("hooks", [])
    return any(
        isinstance(h, dict)
        and "prompt_hook.py" in str(h.get("command", ""))
        and str(h.get("statusMessage", "")).startswith("Neurapt:")
        for h in hooks
    )


def merge_hook_config(path: pathlib.Path, state: pathlib.Path) -> None:
    try:
        current = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"refusing to overwrite invalid hooks JSON at {path}: {exc}")
    if not isinstance(current, dict):
        raise SystemExit(f"refusing to overwrite non-object hooks JSON at {path}")
    hooks = current.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        raise SystemExit(f"refusing to overwrite invalid hooks map at {path}")
    existing = hooks.setdefault("UserPromptSubmit", [])
    if not isinstance(existing, list):
        raise SystemExit(f"refusing to overwrite invalid UserPromptSubmit hooks at {path}")
    existing[:] = [entry for entry in existing if not is_neurapt_hook(entry)]
    existing.extend(hook_config(state)["hooks"]["UserPromptSubmit"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def backup_file(path: pathlib.Path, backup: pathlib.Path) -> None:
    if path.exists():
        target = backup / path.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)


def update_cold_config(config: pathlib.Path, records: list[dict]) -> None:
    text = config.read_text(encoding="utf-8") if config.exists() else ""
    text = re.sub(re.escape(CONFIG_BEGIN) + r".*?" + re.escape(CONFIG_END) + r"\n?", "", text, flags=re.S).rstrip()
    block = [CONFIG_BEGIN]
    for item in records:
        escaped = item["path"].replace("\\", "\\\\").replace('"', '\\"')
        block += ["", "[[skills.config]]", f'path = "{escaped}"', "enabled = false"]
    block += [CONFIG_END]
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(text + "\n\n" + "\n".join(block) + "\n", encoding="utf-8")


def cmd_scan(args: argparse.Namespace) -> int:
    records, broken = discover(args.path or default_scan_roots())
    names = collections.Counter(x["name"] for x in records)
    chars = sum(x["chars"] for x in records)
    redundant = sum(n - 1 for n in names.values() if n > 1)
    result = {
        "skills_detected": len(records), "description_chars": chars, "budget_cap": args.cap,
        "ratio": round(chars / max(args.cap, 1), 2), "over_budget": chars > args.cap,
        "duplicated_names": sum(1 for n in names.values() if n > 1),
        "redundant_copies": redundant, "dead_symlinks": len(broken),
        "recommend_keep_hot": min(args.hot, len(records)),
        "recommend_cold": max(0, len(records) - args.hot),
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"\nNeurapt scan\n\n  {len(records)} skills · {chars:,}/{args.cap:,} description chars ({result['ratio']}x)")
        print("  " + ("⚠ startup Skill metadata exceeds budget" if result["over_budget"] else "✓ within configured budget"))
        print(f"  {redundant} redundant copies · {len(broken)} dead links")
        print(f"\n  Suggested topology: {result['recommend_keep_hot']} hot + {result['recommend_cold']} cold-on-demand")
        print("  Read-only. Nothing was changed.\n")
    return 1 if args.fail_over_budget and result["over_budget"] else 0


def cmd_catalog(args: argparse.Namespace) -> int:
    state = args.state_dir
    records, _ = discover(args.path or default_skill_roots())
    grouped = write_catalog(records, state)
    print(f"cataloged {len(records)} Skills into {len(grouped)} domains at {state}")
    return 0


def cmd_setup(args: argparse.Namespace) -> int:
    if args.apply_cold and not args.yes:
        raise SystemExit("--apply-cold changes Codex config; repeat with --yes after reviewing `neurapt scan`")
    if args.apply_cold and not args.path:
        raise SystemExit("--apply-cold requires an explicit --path to the cold Skill directory")
    state = args.state_dir
    state.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f") + "-" + uuid.uuid4().hex[:6]
    backup = state / "backups" / stamp
    codex = pathlib.Path(os.environ.get("CODEX_HOME", pathlib.Path.home() / ".codex"))
    hooks = codex / "hooks.json"
    config = codex / "config.toml"
    previous_manifest = state / "install.json"
    previous = json.loads(previous_manifest.read_text(encoding="utf-8")) if previous_manifest.exists() else None
    backup_file(hooks, backup)
    backup_file(config, backup)
    original_backup = previous["original_backup"] if previous else str(backup)
    original_exists = previous.get("original_exists", {}) if previous else {
        "hooks": hooks.exists(), "config": config.exists(),
    }
    records, _ = discover(args.path or default_skill_roots())
    write_catalog(records, state)
    shutil.copy2(hook_source(), state / "prompt_hook.py")
    merge_hook_config(hooks, state)
    if args.apply_cold:
        update_cold_config(config, records)
    manifest = {
        "original_backup": original_backup, "latest_backup": str(backup),
        "original_exists": original_exists, "hooks": str(hooks), "config": str(config),
        "cold_applied": args.apply_cold,
        "config_touched": bool(args.apply_cold or (previous and previous.get("config_touched"))),
    }
    (state / "install.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"installed Neurapt at {state}; backup={backup}; cold_applied={str(args.apply_cold).lower()}")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    state = args.state_dir
    checks = {
        "state": state.is_dir(), "index": (state / "domain-index.md").is_file(),
        "hook": (state / "prompt_hook.py").is_file(), "catalog": (state / "catalog.json").is_file(),
    }
    if checks["catalog"]:
        records = json.loads((state / "catalog.json").read_text(encoding="utf-8"))
        checks["skill_paths_resolve"] = all(pathlib.Path(x["path"]).is_file() for x in records)
    else:
        checks["skill_paths_resolve"] = False
    print(json.dumps(checks, indent=2))
    return 0 if all(checks.values()) else 1


def cmd_uninstall(args: argparse.Namespace) -> int:
    state = args.state_dir
    manifest_path = state / "install.json"
    if not manifest_path.is_file():
        raise SystemExit(f"no Neurapt install manifest at {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    hooks = pathlib.Path(manifest["hooks"])
    if hooks.exists():
        try:
            data = json.loads(hooks.read_text(encoding="utf-8"))
            entries = data.get("hooks", {}).get("UserPromptSubmit", [])
            entries[:] = [entry for entry in entries if not is_neurapt_hook(entry)]
            if not entries:
                data.get("hooks", {}).pop("UserPromptSubmit", None)
            if not data.get("hooks"):
                data.pop("hooks", None)
            if data:
                hooks.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            else:
                hooks.unlink()
        except (OSError, json.JSONDecodeError, AttributeError) as exc:
            raise SystemExit(f"could not safely remove Neurapt hook; use backup {manifest['original_backup']}: {exc}")
    config = pathlib.Path(manifest["config"])
    if manifest.get("config_touched") and config.exists():
        text = config.read_text(encoding="utf-8")
        text = re.sub(re.escape(CONFIG_BEGIN) + r".*?" + re.escape(CONFIG_END) + r"\n?", "", text, flags=re.S)
        if text.strip():
            config.write_text(text.rstrip() + "\n", encoding="utf-8")
        else:
            config.unlink()
    print(f"removed Neurapt-owned hook/config entries; emergency backup={manifest['original_backup']}")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="neurapt")
    sub = p.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan")
    scan.add_argument("--json", action="store_true")
    scan.add_argument("--path", action="append", type=pathlib.Path)
    scan.add_argument("--cap", type=int, default=int(os.environ.get("CAP", DEFAULT_CAP)))
    scan.add_argument("--hot", type=int, default=int(os.environ.get("HOT", DEFAULT_HOT)))
    scan.add_argument("--fail-over-budget", action="store_true")
    scan.set_defaults(func=cmd_scan)
    for name, func in (("catalog", cmd_catalog), ("setup", cmd_setup)):
        q = sub.add_parser(name)
        q.add_argument("--path", action="append", type=pathlib.Path)
        q.add_argument("--state-dir", type=pathlib.Path, default=default_state())
        q.set_defaults(func=func)
    setup = sub.choices["setup"]
    setup.add_argument("--apply-cold", action="store_true")
    setup.add_argument("--yes", action="store_true")
    for name, func in (("doctor", cmd_doctor), ("uninstall", cmd_uninstall)):
        q = sub.add_parser(name)
        q.add_argument("--state-dir", type=pathlib.Path, default=default_state())
        q.set_defaults(func=func)
    return p


if __name__ == "__main__":
    ns = parser().parse_args()
    raise SystemExit(ns.func(ns))
