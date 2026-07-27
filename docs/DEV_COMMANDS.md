# Hidden commands

These work, but are deliberately absent from `python unlock.py --help`.

They are maintenance and debugging tools. Someone who just wants their skulls
unlocked should never encounter them — `restore` in particular reads like an
undo, and there is no undo. Hiding them is not about danger; it is about not
offering an action whose name promises something the game will not honour.

Nothing is gated. If you know the name, it runs. Existing scripts and agents
keep working.

---

## Why there is no undo

Unlocks sync to Halo's progression service the next time the game runs. That
service merges upward only — it will not accept a downgrade. Once an unlock has
reached the server it is restored on every subsequent launch regardless of the
local file.

Verified directly on 2026-07-27:

| Step | Result |
|---|---|
| Restored `Progress.sav` from an untouched 24-tag backup | 4,883 bytes, `af6ea016…` |
| Confirmed debug menu off (no `Game.ini`) | — |
| Launched the game, quit | — |
| Re-read the file | 20,871 bytes, **202 tags**, `847605c0…` |
| `CoreSave_0.sav` | **never written** — mtime unchanged |

202 is this tool's own signature: `all` writes 203 tags and the game prunes
`ins_e30_space`. A number that specific can only come from a record of an
earlier write. No property in `Progress.sav` explains it — the save schema is
byte-identical before and after, so there is no local flag.

The mechanism is inferred (server sync is the only candidate that fits) but the
behaviour is confirmed: **removals do not survive a launch.**

---

## The commands

### `restore`

```
python unlock.py restore [--yes] [--json]
```

Rolls the save **file** back to the newest `Progress.sav.bak.*`.

Use it when a write went wrong and you want the previous bytes back. It is a
file-level safety net, nothing more. It does **not** undo unlocking — launch
the game after restoring and the unlocks return.

If you need a specific backup rather than the newest, copy it by hand:

```powershell
Copy-Item "$env:LOCALAPPDATA\Meteorite\Saved\SaveGames\Progress.sav.bak.<stamp>" `
          "$env:LOCALAPPDATA\Meteorite\Saved\SaveGames\Progress.sav" -Force
```

### `remove-tag`

```
python unlock.py remove-tag <tag> [<tag> ...] [--yes]
```

Removes exact tag strings. This is how you investigate server behaviour after a
game patch: write a removal, launch, see what comes back. If everything returns,
the merge-upward behaviour still holds. If something stays removed, that is a
real finding worth chasing.

It is **not** a way to re-lock anything.

### `add-tag`

```
python unlock.py add-tag <tag> [<tag> ...] [--notify] [--yes]
```

Appends tag strings verbatim, with no registry validation. Useful for testing a
tag string you have extracted from the game but not yet added to
`registry_data.py`.

Unknown tags are ignored by the game and silently do nothing — an unrecognised
tag is not an error, it just has no effect. Do not invent tag strings.

`--notify` leaves the tag out of `NotifiedGameplayTags`, so the game presents it
as a *new* unlock. Good for confirming an edit was actually read.

### `list-tags`

```
python unlock.py list-tags [--filter SUBSTRING]
```

Prints every raw tag in both containers (`GameplayTags` and
`NotifiedGameplayTags`). Output is grouped by container with a header line, so
filter and deduplicate if you are parsing it.

### `dump-save`

```
python unlock.py dump-save
```

Pretty-prints the entire save: header, engine version, custom versions, and
every property with its byte offset, type and value.

This is the first thing to run after a game update. If the schema has changed,
you will see it here.

### `dump-json` / `apply-json`

```
python unlock.py dump-json out.json
python unlock.py apply-json out.json [--yes]
```

Round-trips the tag containers through JSON. `apply-json` replaces the
containers wholesale with the file's contents.

Together they are the closest thing to a scriptable snapshot of unlock state —
useful for diffing two saves, or for restoring a known tag set during testing
without touching the rest of the file.

---

## After a game patch

Run these in order:

```
python tests/roundtrip_test.py    # does the parser still round-trip?
python unlock.py dump-save        # has the schema changed?
python tests/registry_test.py     # do real saves still match the registry?
```

`roundtrip_test.py` is the canary. If it fails, the format changed and the
parser will refuse to write rather than guess — which is the correct behaviour.
Fix the parser before touching anything else.

To re-check whether removals still get overwritten:

```
python unlock.py remove-tag Blam.Skull.Iron --yes
# launch the game, quit
python unlock.py status
```

If Iron is back, nothing has changed. If it stayed removed, the server
behaviour has changed and the user-facing docs need revisiting.
