# meteorite-savetool — guide

Unlock skulls, missions and rally points in **Halo: Campaign Evolved** by editing
your save file directly. No debug menu, no mod manager, no game files touched.

Works because unlocks in this game are stored as plain text strings in
`Progress.sav`. Adding a string unlocks the thing. That is the whole trick.

**Verified working:** Iron skull was unlocked with this tool, the debug-menu
config was removed, and Iron still showed as unlocked in the game's normal UI.

Windows only — it reads `%LOCALAPPDATA%` and checks whether the game is running.

---

## Two ways to run this

**Standalone build** — no Python, nothing to install. Close the game,
double-click *Unlock Everything.bat*, launch the game. It's an unsigned
executable, so SmartScreen may warn once: *More info → Run anyway*. If that's
all you need, you can stop reading here.

**From source** — everything below. More control, and you can read every line
before it touches your save.

---

## Quick start

You need **Python 3** ([python.org](https://www.python.org/downloads/) — tick
"Add python.exe to PATH" during install). Nothing else: the tool imports only
Python's standard library, so there is no `pip install` step and no venv.

1. **Close the game.** The tool refuses to run while it is open.
2. Open a terminal in this folder (Shift+Right-click → *Open PowerShell here*).
3. See where you stand:

   ```powershell
   python unlock.py
   ```

4. Unlock everything:

   ```powershell
   python unlock.py all
   ```

5. Launch the game and check.

### There is no undo — read this before step 4

Unlocks sync to Halo's progression service the moment the game next runs. That
service merges upward only; it will not accept a downgrade. Once an unlock has
reached the server it is restored on every launch, whatever your local file
says.

This is not a guess. It was tested directly: `Progress.sav` was rolled all the
way back to an untouched 24-tag backup, the debug menu was switched off, and
the game was launched. It came back with 202 tags — the tool's own signature —
and `CoreSave_0.sav` was never written.

Backups are still written before every change, so the previous bytes are always
recoverable — but recovering the file does not recover your unlock state.
Decide before you run `all`.

---

## What you get

| Category | How many | Source |
|---|---|---|
| Skulls | 56 | game executable — one confirmed in-game |
| Mission unlocks | 11 | extracted from the game's DataTable |
| Difficulty completions | 91 (7 tiers × 13 missions) | same |
| Rally points | 45 | same |
| **Total** | **203 tags** | all read verbatim from game files |

Nothing is guessed. Every tag string was read out of the game's own data, and
`registry_test.py` confirms the registry reproduces every tag that appears in
real save files.

Two things worth knowing:

- **Six skulls are registered but hidden from the in-game list** —
  `CustomBlue`, `CustomRed`, `CustomYellow`, `EnduranceSpec`, `Foreign`,
  `Scarab`. Almost certainly dev entries. Setting them is harmless; they just
  don't appear. The other 50 render fine.
- **There are 7 difficulty tiers, not 4** — `Easy`, `Normal`, `Heroic`,
  `Legendary`, plus `LASO` (Legendary All Skulls On), `Remix`, and
  `Remix.Deathless`.

---

## Commands

### `unlock.py` — the simple one

```powershell
python unlock.py                 # status: what is unlocked right now
python unlock.py all             # unlock everything known
python unlock.py skulls          # only skulls (the safest, fully-verified set)
python unlock.py missions        # only mission unlocks
python unlock.py difficulties    # only difficulty completions
python unlock.py rally           # only the known rally points
python unlock.py registry        # what the tool knows about, and how it knows
```

### The debug menu

The game ships with a hidden developer menu — free camera, skull toggles,
teleport, and more. It is switched on by a config file the game does not create
for you.

```powershell
python unlock.py debug-menu           # is it on?
python unlock.py debug-menu on        # turn it on
python unlock.py debug-menu off       # turn it back off
```

Or do everything at once:

```powershell
python unlock.py all --with-debug-menu
```

This writes six `bEnableDebugMenu*=True` keys to:

```
%LOCALAPPDATA%\Meteorite\Saved\Config\Windows\Game.ini
```

and marks that file **read-only** — otherwise the game rewrites it on exit and
the setting is lost. Any other settings already in the file are preserved, and
the previous version is backed up to `backups\` first.

Note this is the one feature that changes a file **outside** your save. `off`
removes only the debug-menu section, leaving everything else intact.

Flags, usable before or after the command:

| Flag | Meaning |
|---|---|
| `--dry-run` | show exactly what would change, write nothing |
| `--yes` / `-y` | skip the confirmation prompt |
| `--json` | machine-readable output (for scripts and agents) |
| `--save PATH` | target a different save file |
| `--force` | write even if the game appears to be running |

Try `--dry-run` first if you want to see the plan:

```powershell
python unlock.py all --dry-run
```

### Picking individual things

Same command, more precise verbs.

```powershell
python unlock.py list-skulls
python unlock.py enable-skull iron
python unlock.py enable-skull "grunt birthday party" mythic
```

Skull names are forgiving — all of these mean the same skull:

```
iron    Iron    IRON    skull_iron    Blam.Skull.Iron
"black eye"    blackeye    black_eye    BlackEye
```

Partial names work when unambiguous (`thunder` → `Thunderstorm`). Ambiguous ones
are rejected with the list of candidates rather than a silent wrong guess.

`enable-skull --notify` leaves the skull out of the "already seen" list, so the
game shows it as a **new** unlock. Nice for confirming an edit actually landed.

### The rest

```powershell
python tests\cli_test.py                     # end-to-end checks
python tests\roundtrip_test.py               # prove the parser is lossless
.\tools\backup.ps1 -Label before-something   # snapshot both saves + checksums
```

There are also maintenance and debugging commands — working with backups
directly, dumping the save's structure, editing raw tag strings. They are
hidden from `--help` because none of them do what someone hoping to undo an
unlock would want. See [DEV_COMMANDS.md](https://github.com/Jesusrz001/meteorite-savetool/blob/main/docs/DEV_COMMANDS.md).

---

## Is this safe?

Every write does all of this, and aborts if any step fails:

1. **Refuses to run if the game is open** — a running game would overwrite you.
2. **Writes a backup first** — `Progress.sav.bak.<UTC timestamp>`, next to the save.
3. **Re-parses its own output** and re-serializes it; the two must match exactly.
4. **Proves only values changed** — it copies every original value back into the
   new file and requires the result to be the *original bytes*. If property
   order, names, types or the header shifted, it stops.
5. **Writes to a temp file**, reads it back, compares, then renames atomically.
6. **Prints the old and new SHA256** so you can see what happened.

The parser also refuses to guess. Any property type or struct layout it does not
recognise raises an error instead of being approximated.

Your campaign progress is never touched — the tool only ever appends unlock
tags, and `remove-tag` acts on exactly the tags you name.

`disable-skull` and `lock-skulls` used to live here. They were removed: the
server restores anything they took away, so they could not do what their names
promised.

`CoreSave_0.sav` (your actual campaign save) is never opened for writing. It is a
different format entirely — magic `HALO`, not Unreal's `GVAS`.

### If something goes wrong

Every write leaves a backup next to the save. To put the previous bytes back:

```powershell
Copy-Item "$env:LOCALAPPDATA\Meteorite\Saved\SaveGames\Progress.sav.bak.<stamp>" `
  "$env:LOCALAPPDATA\Meteorite\Saved\SaveGames\Progress.sav" -Force
```

Worst case, deleting `Progress.sav` makes the game build a fresh one. You would
lose menu progress, **not** your campaign saves.

Neither recovers unlocks you have already applied — the server restores those
on the next launch either way. See [DEV_COMMANDS.md](https://github.com/Jesusrz001/meteorite-savetool/blob/main/docs/DEV_COMMANDS.md) for the
maintenance commands and the evidence behind that.

---

## Troubleshooting

**"save not found"** — launch the game once and quit; it creates the file at
`%LOCALAPPDATA%\Meteorite\Saved\SaveGames\Progress.sav`.

**"game appears to be running"** — close it. If it crashed and left a process
behind, check Task Manager, or use `--force` if you are sure.

**"python is not recognized"** — Python is not on your PATH. Reinstall it with
"Add python.exe to PATH" ticked, or use the full path to `python.exe`.

**A skull did not appear in game** — some may need a mission completed as well.
`--notify` is a good diagnostic: if the game shows it as a *new* unlock, your
edit was read correctly.

**"not a GVAS save"** — you pointed it at `CoreSave_0.sav` or another file.
It only handles `Progress.sav`.

**"post-header byte ... refusing to continue"** — a game update likely changed
the format. Do not force it; the guard is doing its job.

---

## For other Claude instances / scripts

`--json` gives structured output on every command. Writes require `--yes`
explicitly — a JSON-mode write without it returns
`{"error": "pass --yes with --json to write"}` and exit code 1, so an agent
cannot modify a save by accident.

```powershell
python unlock.py status --json      # {"groups": {...}, "unrecognized_tags": [...]}
python unlock.py registry --json    # every known tag with a confidence label
python unlock.py all --json --yes   # {"added": [...], "inferred_count": N}
```

Confidence labels in the registry: `verified` (read from game files),
`observed` (seen in a real save), `inferred` (built from a naming pattern).
Prefer `verified` when correctness matters.

Use `progress_parser.SaveFile` directly for anything else — `parse()` /
`serialize()` are lossless and `walk()` yields `(path, property)` pairs.

---

## Files

| Path | Purpose |
|---|---|
| `unlock.py` | **the only command you run** |
| `AGENTS.md` | instructions for AI agents |
| `src\progress_parser.py` | the save format reader/writer |
| `src\progress_modifier.py` | save-editing engine behind the CLI |
| `src\registry.py` | what is unlockable, with provenance |
| `src\registry_data.py` | generated tag data extracted from the game |
| `src\debugmenu.py` | debug-menu `Game.ini` handling |
| `docs\GUIDE.md` / `guide.html` | this guide |
| `docs\format.md` | the file format, byte by byte |
| `docs\unlockables.md` | research findings and confidence levels |
| `docs\report.md` | in-game validation evidence |
| `docs\packaging.md` | how releases are built |
| `tests\cli_test.py` | 137 end-to-end CLI checks |
| `tests\roundtrip_test.py` | correctness proof — the game-patch canary |
| `tests\registry_test.py` | checks the registry against tags in real saves |
| `tools\backup.ps1` | manual snapshots with checksums |
| `backups\` | snapshots, each with `checksums.txt` |

---

## Compatibility

Built against **Halo: Campaign Evolved**, Steam AppID 2806050, Unreal Engine
5.5.4, build `++Meteorite+Rel-i343-Meteorite-2606-CU2`.

A game patch could change the save format. If it does, `roundtrip_test.py` is the
canary — run it first. If it fails, the parser stops rather than writing
something it does not understand.

---

## Disclaimer

Unofficial fan tool. Not affiliated with or endorsed by 343 Industries, Xbox
Game Studios, or Microsoft. Halo and Halo: Campaign Evolved are their
trademarks.

It edits **your own local single-player save**. The game has no multiplayer and
no anti-cheat, so there is nobody to cheat against and no other player affected.
Two honest caveats anyway:

- Unlocking things you haven't earned can spoil content, and may fire Steam
  achievements you'd rather earn yourself.
- **It cannot be undone.** Unlocks reach Halo's servers on the next launch and
  merge into your account permanently. No local action reverses that.
- Save editing is inherently at your own risk. The tool backs up before every
  write, but your saves are your responsibility. No warranty of any kind.

Nothing here modifies, patches, or redistributes game files.
