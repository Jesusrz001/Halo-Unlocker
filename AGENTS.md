# AGENTS.md — instructions for AI agents

You are operating a save-file editor for **Halo: Campaign Evolved**. This file
tells you how to drive it safely. If a human asked you to "unlock everything",
the whole job is one command — read *Safety rules* first.

> ## Read this before you promise anything
>
> **Unlocking is irreversible, and you must tell the human so before you do it.**
>
> Unlocks sync to Halo's progression service the next time the game launches.
> That service merges upward only — it never accepts a downgrade. Once an
> unlock has reached the server it is restored on every subsequent launch
> regardless of the local file.
>
> This was verified directly: `Progress.sav` was rolled back to an untouched
> 24-tag backup, the debug menu was disabled, and the game was launched. It
> came back with 202 tags — the tool's own signature — while `CoreSave_0.sav`
> was never written. Removing tags locally, restoring backups, and deleting
> the save all fail to reverse an unlock.
>
> Consequences for you:
> - Never tell a human an unlock can be undone. It cannot.
> - `restore` rolls back the **file**, not the unlock state. Do not present it
>   as an undo.
> - Confirm explicitly before any unlocking write. "You can always restore" is
>   not true and must not be part of your reasoning.
> - The subtractive commands (`disable-skull`, `lock-skulls`, `disable-all`)
>   have been **removed** because they could not deliver what their names
>   promised. Do not try to reimplement them via `remove-tag`.

## Environment

- Windows. Python 3 on `PATH` as `python`. **The tool has no runtime
  dependencies** — standard library only. Never `pip install` anything to make
  the CLI work; if an import fails, something else is wrong.
  (One exception, and only this one: `tools\package.ps1 -Target exe` installs
  PyInstaller into a throwaway build venv under `dist\`. That is a build step,
  not a runtime dependency, and it never touches shipped code.)
- **`unlock.py` in the project root is the only entry point.** Everything else
  lives in `src/` and is internal — do not invoke those modules as scripts.
- Run from the project root, or pass absolute paths.
- Default save: `%LOCALAPPDATA%\Meteorite\Saved\SaveGames\Progress.sav`
- Default debug-menu config: `%LOCALAPPDATA%\Meteorite\Saved\Config\Windows\Game.ini`

## Safety rules

1. **The game must be closed before any write.** The tool enforces this for the
   live save and refuses with exit code 1. Do not pass `--force` to get around
   it — ask the human to close the game.
2. **Never touch `CoreSave_0.sav`.** That is the campaign save, a different
   format (magic `HALO`, not `GVAS`). This tool never writes it and neither
   should you.
3. **`--json` writes require `--yes`.** Without it you get
   `{"error": "pass --yes with --json to write"}` and exit 1. This exists so you
   cannot modify a save as a side effect of inspecting one.
4. **Confirm with the human before writing.** Reads are free; writes change
   someone's game progress. `--dry-run` shows exactly what would change and is
   never blocked, even while the game is running.
5. Do not edit `src/registry_data.py` by hand — it is generated from extracted
   game data. Do not invent tag strings.

## Reading state

```powershell
python unlock.py status --json
python unlock.py registry --json
python unlock.py list-skulls --json
python unlock.py list-tags --filter Skull
python unlock.py dump-save                 # every field with byte offsets
```

`status --json`:

```json
{
  "groups": {
    "skulls":       {"label": "Skulls", "total": 56, "unlocked": 56, "missing": [], "confidence": ["verified"]},
    "missions":     {"total": 11, "...": "..."},
    "difficulties": {"total": 91, "...": "..."},
    "rally":        {"total": 45, "...": "..."}
  },
  "unrecognized_tags": ["..."],
  "total_tags": 203,
  "debug_menu": "on" | "off" | "missing"
}
```

`unrecognized_tags` are tags in the save that are not in the registry — normally
genuine progress the player earned. Not errors.

`registry --json` returns every known tag with a `confidence` field: `verified`
(read from game files), `observed` (seen in a real save), `inferred`
(pattern-built). **Everything is currently `verified`.** If you ever see
`inferred`, treat that tag as unproven.

It also returns `pruned_by_game` — tags the game itself strips out on its next
save. `status` will always report those as missing. That is the game's behaviour,
not a failure, and re-adding them is harmless but pointless.

## Writing

```powershell
python unlock.py all --json --yes                    # everything
python unlock.py skulls --json --yes                 # one category
python unlock.py all --with-debug-menu --json --yes  # everything + debug menu
python unlock.py restore --json --yes                # roll the FILE back (not an undo)
```

Per-item control:

```powershell
python unlock.py enable-skull iron --yes
python unlock.py add-tag Blam.Skull.Iron --yes
python unlock.py remove-tag Blam.Skull.Iron --yes   # debugging only - see below
python unlock.py dump-json out.json
python unlock.py apply-json out.json --yes
```

`remove-tag` still exists because it is how you investigate the server's
behaviour after a game patch — write a removal, launch, see what comes back.
It is **not** a way to lock something again: the tag returns on the next
launch. If a human asks you to re-lock or remove an unlock, tell them it is
not possible rather than running this and implying it worked.

Skull names are case- and spacing-insensitive: `iron`, `IRON`, `skull_iron` and
`Blam.Skull.Iron` all resolve. Ambiguous prefixes are **rejected** with the
candidate list rather than resolved arbitrarily — surface that to the human
instead of picking one.

## Debug menu

```powershell
python unlock.py debug-menu            # status
python unlock.py debug-menu on --yes   # enable
python unlock.py debug-menu off --yes  # revert
```

Writes six `bEnableDebugMenu*=True` keys to `Game.ini` and marks it **read-only**
so the game cannot overwrite it on exit. Other sections in the file are
preserved. This is a config change outside the save file — say so explicitly when
reporting what you did.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | refused or failed — read the error, do not retry blindly |
| 2 | bad usage / missing fixture |

Common refusals: game running, `--json` without `--yes`, save not found, file is
not a GVAS save, unknown or ambiguous skull name.

## Verifying your work

```powershell
python tests\cli_test.py         # 109 end-to-end checks
python tests\roundtrip_test.py   # parser is lossless - the game-patch canary
python tests\registry_test.py    # registry matches real save contents
```

Run `cli_test.py` after changing any code here. It writes only to temp copies of
`tests/fixture.sav` and never touches a live save.

## Using the library directly

```python
import sys; sys.path.insert(0, "src")
from progress_parser import SaveFile
save = SaveFile.parse(path)
save.serialize()          # lossless: equals the original bytes if unmodified
save.tag_containers()     # {"GameplayTags": TagContainer, "NotifiedGameplayTags": ...}
for path_str, prop in save.walk(): ...
```

Unlocks are the **presence of a string** in `GameplayTags` — not a bitfield.
`NotifiedGameplayTags` mirrors it and tracks which unlocks already showed their
"new!" toast; keep the two in sync unless you deliberately want the toast.

The save is **UE 5.4+ tagged-property format**, not the widely-documented UE4
GVAS layout. `FName` is a bare `FString` with no trailing number, `Size` is
`int32`, the type is a recursive `FPropertyTypeName`, and `ArrayIndex` / struct
GUIDs appear only when an `EPropertyTagFlags` bit says so. Parsing it per the UE4
spec corrupts the file. See `docs/format.md`.

## What not to do

- Do not write tag strings you invented or pattern-matched.
- Do not disable, weaken, or work around the verification steps in
  `progress_modifier.write_save`.
- Do not delete backups (`*.bak.*`, `backups\`) — they are the user's only way
  back to a known-good **file**, even though they cannot reverse an unlock.
- Do not describe any operation as reversible. Unlocking is permanent.
- Do not redistribute anything under `extract\` — it contains a third-party
  binary and assets extracted from the game.
- Do not change `Game.ini` unless the human asked for the debug menu.
