# Halo: Campaign Evolved — unlocker

Unlocks every skull, mission, difficulty tier and rally point by editing your
save file. Also switches the hidden in-game **debug menu** on or off.

Confirmed working in-game: 56 skulls, 15 missions, 45 rally points.

Windows only — it reads `%LOCALAPPDATA%` and checks for the running game.

## Get started

**Visual Interface (GUI) — No commands needed!**
Double-click **`Launch GUI.bat`** in the project folder (or run `python unlock.py gui`). A visual window will open where you can view your progress, unlock all or specific skulls/missions/LASO, and enable the debug menu in 1 click.

**Just want the unlocks?** Grab the **standalone build** — no Python, nothing to
install. Close the game, double-click *Launch GUI.bat* or *Unlock Everything.bat*, done. It's an
unsigned executable, so Windows SmartScreen may warn once; *More info → Run
anyway*.

**Running from source** needs [Python 3](https://www.python.org/downloads/).
During install, tick **“Add python.exe to PATH”** — if you miss that checkbox,
`python` won't work in your terminal and you'll have to re-run the installer.

Then **close the game** and run:

```
Launch GUI.bat
```
or via command line:
```
python unlock.py all
```

That's it.

> **This is one-way. There is no undo.** Unlocks sync to Halo's progression
> service the next time the game runs, and that service only ever merges
> upward — it will not accept a downgrade. Once an unlock has reached the
> server it comes back on every launch no matter what the local file says.
> Be sure before you run it.

To also switch on the debug menu (free camera, skull toggles, teleport):

```
python unlock.py all --with-debug-menu
```

## Everyday commands

```
python unlock.py                   what's unlocked right now
python unlock.py all               unlock everything
python unlock.py skulls            just the skulls
python unlock.py debug-menu on     enable the debug menu
python unlock.py --help            everything else
```

Add `--dry-run` to any command to see what it would do without touching
anything.

## Is it safe?

Every write backs up your save first, verifies the rewritten file byte-for-byte,
and refuses to run while the game is open. Your campaign progress is never
touched — `CoreSave_0.sav` is never written to.

Backups pile up next to the save as `Progress.sav.bak.<timestamp>`, so the
previous bytes are always recoverable. That said, recovering the file does not
undo an unlock — see the warning above. Maintenance commands for working with
backups directly are in [DEV_COMMANDS.md](https://github.com/Jesusrz001/Halo-Unlocker/blob/main/docs/DEV_COMMANDS.md).

## More

| | |
|---|---|
| Full walkthrough | [docs/GUIDE.md](docs/GUIDE.md) · [docs/guide.html](docs/guide.html) |
| Driving this with an AI agent | [AGENTS.md](AGENTS.md) |
| How the save format works | [docs/format.md](docs/format.md) |
| Where the unlock data came from | [docs/unlockables.md](docs/unlockables.md) |
| Proof it works in-game | [docs/report.md](docs/report.md) |
| Building and releasing | [docs/packaging.md](docs/packaging.md) |

**The tool itself has no third-party packages — Python's standard library only.**
Nothing to `pip install` to run it. (Building the optional standalone `.exe` uses
PyInstaller in a throwaway build venv; that never touches the shipped code.)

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
  are merged into your account permanently. Restoring a backup, deleting the
  save, and turning the debug menu off all fail to reverse it — verified
  directly: a rollback to an untouched 24-tag save came back as 202 tags on the
  next launch.
- Save editing is inherently at your own risk. The tool backs up before every
  write, but your saves are your responsibility. No warranty of any kind.

Nothing here modifies, patches, or redistributes game files.

## Layout

```
unlock.py     the only command you run
src/          parser, registry, debug-menu handling
docs/         guides, research notes, packaging
tests/        137 end-to-end checks (python tests/cli_test.py)
tools/        backup and release scripts
```

## Building a release

```powershell
.\tools\package.ps1 -Target all     # user zip, dev zip, and standalone exe
```

See [docs/packaging.md](docs/packaging.md).

Built for Halo: Campaign Evolved, Steam AppID 2806050, Unreal Engine 5.5.4.
A game patch could change the save format — `python tests/roundtrip_test.py` is
the canary. If it fails, the tool refuses to write rather than guessing.
