# Neurapt implementation brief

## Goal

Turn the existing read-only Skill budget scanner into a reversible capability
governor: diagnose startup metadata pressure, keep a small hot set visible, and
make cold Skills discoverable through progressive, Agent-led disclosure.

## User contract

- `scan` remains read-only and dependency-free.
- `setup` installs only Neurapt's hook and generated catalogs by default.
- Existing Codex configuration is never replaced wholesale.
- Cold disabling is explicit (`--apply-cold --yes`) and backed up first.
- `uninstall` surgically removes Neurapt-owned entries; backups remain available
  for emergency full-file recovery.
- Catalogs contain names, descriptions, and local paths, never Skill bodies.
- No developer-specific absolute paths are shipped in source or examples.

## Architecture

```text
neurapt scan
  -> metadata budget and duplicate diagnosis

neurapt setup
  -> discover local SKILL.md files
  -> group them into compact capability catalogs
  -> install UserPromptSubmit hook
  -> optionally append exact enabled=false entries for selected cold Skills

user request
  -> hook injects a compact navigation pointer
  -> Agent reads capability index
  -> Agent chooses zero or one domain
  -> Agent reads one domain catalog
  -> Agent reads zero or one complete SKILL.md
```

## Verification

- Scanner regression on bundled samples.
- Ordinary prompt negative case injects no context.
- Specialized prompt injects a valid index pointer.
- Explicit `$name` injects an exact Skill pointer when present.
- Catalog generation resolves every emitted Skill path.
- Setup is idempotent and preserves unrelated config content.
- Uninstall restores the original hook/config files.
- Repository privacy scan rejects home-directory names, credentials, or copied
  private Skill bodies.

## Risks and rollback

Host hook formats and config conventions may evolve. The installer therefore
uses isolated Neurapt-owned files, bounded TOML markers, backups, and a doctor
command. Uninstall restores pre-install files and removes only Neurapt-owned
artifacts.
