# Packaging and releases

How to build the distributables, what goes in each, and the rules that keep
personal and game-derived files out of them.

## Build

```powershell
.\tools\package.ps1 -Target user    # players who have Python
.\tools\package.ps1 -Target dev     # developers and AI agents
.\tools\package.ps1 -Target exe     # standalone, no Python needed
.\tools\package.ps1 -Target all     # all three; tests run once, not three times
```

Output lands in `dist\` as both a folder and a `.zip`, with a SHA256 printed for
each.

Every target, in order: runs the test suite and **refuses to package if it
fails**, stages only manifest-listed files, **hard-fails if anything personal or
game-derived reaches staging**, zips, then verifies from a clean temp
extraction. Keep all four of those if you rewrite it.

`-SkipTests` exists for iteration. Do not use it for a real release.

## What each target ships

| | user | dev | exe |
|---|---|---|---|
| `unlock.py`, `src/` | ✓ | ✓ | compiled in |
| `README.md`, `docs/GUIDE.md`, `docs/guide.html` | ✓ | ✓ | own `README.txt` |
| `AGENTS.md` | | ✓ | |
| `tests/` | | ✓ | |
| `docs/format.md`, `unlockables.md`, `report.md` | | ✓ | |
| `tools/` | | ✓ | |
| `Unlock.exe` + double-click `.bat` wrappers | | | ✓ |

Roughly 30 KB (user), 58 KB (dev), and a single-file exe.

**Never shipped, in any target:** `backups/`, `snapshots/`, `extract/`, `dist/`,
`__pycache__`, and every `.sav` except `tests/fixture.sav`.

- `backups/` and `snapshots/` hold **real save files** — someone's actual
  campaign progress.
- `extract/` holds a **third-party binary** (`retoc.exe`) and **assets extracted
  from the game**. Not ours to redistribute. `unlockables.md` documents how to
  recreate the folder from a local install.
- `tests/fixture.sav` is safe: it is a real save with the tag lists emptied, so
  it carries no personal progress.

## The standalone exe

`-Target exe` builds `Unlock.exe` with PyInstaller in a throwaway venv under
`dist\.buildvenv`. **This is the only place PyInstaller appears** — it is a build
tool, never a runtime dependency, and the shipped Python code is unchanged.

It ships four double-click wrappers (*Unlock Everything*, *Show Status*, *Enable
Debug Menu*, *Undo*) plus a plain-text `README.txt` written for someone who has
never opened a terminal. Each `.bat` does `cd /d "%~dp0"` so it works wherever
the folder lands, and pauses at the end so the window stays open.

**It is unsigned**, so SmartScreen will warn on first run. The exe `README.txt`
says so up front rather than letting the user hit it cold. If this ever gets
wide distribution, code signing is the fix — not telling people to click through
warnings.

## The stable contract

Installers, wrappers and scripts should depend on these three things only:

```
<install-dir>\unlock.py        the entry point, always at the root
python unlock.py all           unlocks everything
python unlock.py --json ...    machine-readable output
```

Everything under `src/`, `docs/` and `tests/` is internal and may be
restructured. Anything that reaches past `unlock.py` will break.

## Repository map

```
unlock.py ─────────────── entry point. The only script anyone runs.
README.md ─────────────── end users
AGENTS.md ─────────────── AI agents: JSON contract, exit codes, safety rules

src/ ──────────────────── engine
  progress_parser.py ···· UE5 save reader/writer, lossless
  progress_modifier.py ·· write path + the 6-step safety verification
  registry.py ··········· what is unlockable, with provenance
  registry_data.py ······ GENERATED from extracted game data - never hand-edit
  debugmenu.py ·········· Game.ini debug-menu handling

docs/
  GUIDE.md, guide.html ·· end users
  format.md ············· the save format, byte by byte
  unlockables.md ········ research, provenance, extraction recipe
  report.md ············· in-game validation evidence
  packaging.md ·········· this file

tests/
  fixture.sav ··········· neutral save, tag lists emptied
  cli_test.py ··········· 137 end-to-end checks - the release gate
  roundtrip_test.py ····· parser losslessness - the game-patch canary
  registry_test.py ······ registry vs tags real saves contain

tools/
  backup.ps1 ············ manual save snapshots + checksums
  package.ps1 ··········· this build script

backups/, extract/, dist/  gitignored. Never ship.
```

## Release checklist

1. `python tests\cli_test.py` — must be 109/109.
2. `.\tools\package.ps1 -Target all`.
3. Confirm the dev zip passes `python tests\cli_test.py` **from inside the
   extracted copy**. That is the real proof it is self-contained; the script
   already does this.
4. Record the printed SHA256 for each artifact in the release notes.

## Gotchas that have already cost time

- **PowerShell `| Select-Object -First N` stops the upstream command** and leaves
  `$LASTEXITCODE` non-zero on a perfectly healthy run. Capture to a variable,
  then slice. This produced a false "package is broken" twice.
- **Writes are refused while the game is running** — but only for the live save
  path, not for copies. Correct behaviour; do not defeat it.
- **`Game.ini` is deliberately read-only** after `debug-menu on`, or the game
  overwrites it on exit. Anything that copies or cleans config must preserve
  that attribute.
- **Cross-volume `Move-Item` is copy-then-delete**, and the delete fails if any
  process — including your own shell — has the directory open.

## Do not

- Add a runtime dependency, or a `requirements.txt`.
- Modify `src/progress_modifier.write_save`. Its six verification steps are what
  make writes safe.
- Hand-edit `src/registry_data.py`; it is generated.
- Ship `backups/` or `extract/` in any form.
