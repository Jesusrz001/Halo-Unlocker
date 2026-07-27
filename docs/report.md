# Validation report

**Date:** 2026-07-26 · **Game:** Halo: Campaign Evolved (Steam 2806050), UE 5.5.4 "Meteorite"
**Target:** `%LOCALAPPDATA%\Meteorite\Saved\SaveGames\Progress.sav`

## Verdict: PASS

Skull unlocks live in `Progress.sav`, in the `GameplayTags` gameplay-tag
container. They can be written externally and **persist without the debug-menu
`Game.ini` override**. The fallback hypothesis (flags living in
`CoreSave_0.sav`) was not needed — `CoreSave_0.sav` was never modified.

---

## The decisive test

| Step | Action | Result |
|---|---|---|
| 1 | Backup `Progress.sav` + `CoreSave_0.sav`, record SHA256 | `AF6EA016…5726B0` / `14F24C19…3DF96C` |
| 2 | `enable-skull iron --notify` on the live save | `AF6EA016…` → `1D9D8286…` (4883 → 4903 bytes) |
| 3 | Rename `Game.ini` → `Game.ini.disabled` (debug menu OFF) | content also copied to `backups\Game.ini.snapshot` |
| 4 | Launch game, confirm debug menu gone | confirmed gone |
| 5 | Navigate **vanilla** Skulls UI, look for Iron | **Iron present and unlocked** |
| 6 | Quit; restore `Game.ini`, re-set read-only | 263 bytes, `IsReadOnly=True` — as found |

Iron was written by an external tool, and the game — with its debug menu
disabled — displayed it as unlocked in its own UI. That is the success
criterion, met exactly as specified.

### Corroboration the game itself provided

Iron was written with `--notify`, which deliberately adds the tag to
`GameplayTags` but **not** `NotifiedGameplayTags`, leaving the unlock flagged as
new. After the play session the save read:

```
BBF162C13FAD3841838FCCB8DA7027994117C4255211E1B26E7416427B84EE5B  (4923 bytes)
```

That is **byte-for-byte identical** to what `progress_modifier.py` produces when
enabling Iron with default (synced) behaviour, generated earlier during testing
on a scratch copy.

Two independent conclusions follow:

1. The game read the tag, recognised it as a *new* unlock, showed the
   notification, and then wrote the tag into `NotifiedGameplayTags` itself.
   The edit was genuinely ingested, not displayed from a cache.
2. **The game's own serializer and this tool's serializer produced identical
   bytes.** This is stronger evidence of format correctness than the
   `uesave-rs` cross-check that was skipped — that tool merely agreeing on a
   parse would not have proven write fidelity against the shipping engine.

---

## Full unlock confirmed in-game

After extracting the authoritative tag registry and applying all 203 tags:

| Category | Count | In-game result |
|---|---|---|
| Skulls | 56 | 50 appear in the Skulls list; 6 registered but hidden |
| Mission unlocks | 11 | confirmed |
| Difficulty completions | 91 | confirmed |
| Rally points | 45 | **confirmed present by the user** |

The six skulls absent from the UI — `CustomBlue`, `CustomRed`, `CustomYellow`,
`EnduranceSpec`, `Foreign`, `Scarab` — were flagged as suspected development
entries *before* the check, and were exactly the six that did not appear. They
are real registered tags the game does not surface.

A useful control: at the point where skulls were written but mission tags were
not, mission select still showed genuine progress. The tool changed only what it
claimed to.

---

## Bulk unlock

With the format validated, all remaining skulls were enabled:

```
unlock.py skulls        (then called progress_modifier.py enable-all)
BBF162C1…7B84EE5B  (4923 bytes)  →  1719747E…A792B55E  (7133 bytes)
56/56 skulls unlocked
```

Post-write verification:

| Check | Result |
|---|---|
| Skulls unlocked | 56 / 56 |
| `Blam.Progress.Mission.*` tags | 14 per container, both containers — unchanged |
| `bHasPreviouslyCompletedCalibration` | `True` at `0x07ef` — unchanged offset and value |
| `bPlayerTrainingValid` | `True` at `0x089f` — unchanged |
| `TrainingBlobBitvector{Low,High}[0..1]` | unchanged at `0x0940`/`0x097a`/`0x09b8`/`0x09f3` |
| Round-trip, all `Progress.sav` on disk | 3/3 byte-identical |

Unchanged offsets for every property *ahead of* the tag containers confirm the
size rewrite propagated correctly and nothing shifted.

---

## Safety machinery that ran on every write

1. Refuse to write if `HaloCampaignEvolved`/`Meteorite` is running (`--force` overrides).
2. Copy target to `Progress.sav.bak.<UTC>` before touching it.
3. Serialize in memory, then re-parse and re-serialize the result — must be self-consistent.
4. `verify_structure_unchanged`: re-parse the new bytes, copy **every** scalar
   and tag list back from the original, re-serialize, and require the original
   bytes exactly. This proves only *values* changed — never property order,
   names, types, flags, or the header.
5. Write to `.tmp`, read back and compare, then `os.replace` (atomic).
6. Print old and new SHA256.

No write path can silently corrupt the file: steps 3–5 all abort before the
atomic rename.

---

## What was corrected along the way

- **The format spec in the brief was wrong for this file.** It described the
  UE4-era layout. This is UE 5.4+: `FName` is a bare `FString` (no `Number`),
  `Size` is `int32` not `int64`, the type is a recursive `FPropertyTypeName`,
  and `ArrayIndex`/struct GUIDs appear only when an `EPropertyTagFlags` bit says
  so. See `format.md` §1 for the six corrections with proofs. Writing per the
  brief would have corrupted the save.
- **"There is no Iron skull" was wrong.** An early read of the save showed only
  Campaign Evolved's own skull names, because a save lists only *unlocked*
  skulls. Scanning `HaloCampaignEvolved.exe` for `Blam.Skull.*` literals
  recovered the full 56-skull registry, classic names included.
- **Phase 1's 8-snapshot byte-diff was skipped** (user-approved). Once unlocks
  proved to be plaintext tags rather than a bitfield, diffing on/off pairs would
  have cost 8 launch cycles to rediscover what parsing showed directly.
- **`uesave-rs` cross-check was skipped** (user-approved). The round-trip test
  plus the game's own byte-identical re-save supersede it.

## Two unidentified fields

Both are preserved verbatim and never interpreted:

- `0x0729` — one `0x00` byte between `SaveGameClassName` and the first property.
  Parser halts if non-zero.
- `0x130f`–`0x1312` — 4-byte tail (`00000000`) after the root `None`. Nested
  property lists have no such tail.

Neither affects correctness: they survive round-trip untouched.

## Notes / possible follow-ups

- Several registry entries look like development or variant skulls rather than
  player-facing ones — `CustomRed`, `CustomBlue`, `CustomYellow`, `Scarab`,
  `EnduranceSpec`, `Foreign`. Confirmed in-game afterwards: these six do not
  appear in the Skulls list at all. If any ever misbehaves,
  `unlock.py disable-skull <name>` removes it, or `unlock.py lock-skulls`
  re-locks every skull while leaving mission progress alone.
- Localized display names and skull descriptions live in `.locres` files inside
  `Meteorite\Content\Paks\*.ucas` and were not extracted (needs an Oodle-capable
  extractor). Friendly names shown by the tool are mechanical CamelCase splits.
- `CoreSave_0.sav` (magic `HALO`, native Blam format, not `GVAS`) was never
  written to at any point.

## Recovery

Full snapshots, each with `checksums.txt`:

```
backups\20260726-135422Z-baseline\           pristine, before anything
backups\20260726-142934Z-pre-iron-edit\      immediately before the first write
backups\20260726-145814Z-post-iron-validated\ after in-game validation, before enable-all
backups\Game.ini.snapshot                    debug-menu config contents
```

Plus per-write backups beside the live save as `Progress.sav.bak.<UTC>`.

To revert everything:

```powershell
Copy-Item "backups\20260726-135422Z-baseline\Progress.sav" `
  "$env:LOCALAPPDATA\Meteorite\Saved\SaveGames\Progress.sav" -Force
```
