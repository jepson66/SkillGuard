#!/usr/bin/env python3
"""UserPromptSubmit hook for progressive Skill discovery."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent
INDEX = ROOT / "domain-index.md"
CATALOG = ROOT / "catalog.json"
ORDINARY = (
    r"^\s*(?:你好|您好|谢谢|好的|ok|hi|hello)[?？!！,.，。\s]*$",
    r"^\s*(?:几点了|今天几号|讲个笑话|随便聊聊)[?？!！,.，。\s]*$",
)


def output(context):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "UserPromptSubmit", "additionalContext": context,
    }}, ensure_ascii=False))


def main():
    try:
        event = json.load(sys.stdin)
        prompt = str(event.get("prompt", "")).strip()
        if not prompt or any(re.search(pattern, prompt, re.I) for pattern in ORDINARY):
            return 0
        explicit = re.search(r"(?<!\w)\$([A-Za-z0-9_.:-]+)", prompt)
        if explicit and CATALOG.is_file():
            wanted = explicit.group(1).lower()
            matches = [x for x in json.loads(CATALOG.read_text(encoding="utf-8")) if x["name"].lower() == wanted]
            if matches:
                output("NEURAPT EXACT SKILL REQUEST\nRead this SKILL.md completely before acting: %s" % matches[0]["path"])
                return 0
        output(
            "NEURAPT CAPABILITY NAVIGATOR (not native Skill registration)\n"
            "This request may or may not need a cold workflow. Do not ask the user to name one. "
            "Choose zero or one capability semantically by reading the compact index at %s, then "
            "follow its progressive-disclosure instructions. Do not select by keyword alone or force "
            "a Skill when none fits." % INDEX
        )
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
