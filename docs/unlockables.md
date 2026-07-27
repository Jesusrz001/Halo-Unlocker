# Unlockables research

What is unlockable in Halo: Campaign Evolved via `Progress.sav`, and where each
fact came from. **Every tag string here was read verbatim from the game's own
files.** Nothing is inferred.

---

## Summary

| Category | Count | Source |
|---|---|---|
| Skulls | 56 | `Blam.Skull.*` literals in `HaloCampaignEvolved.exe` |
| Mission unlocks | 11 | `DT_MissionProgressionGameplayTags.uasset` |
| Difficulty completions | 91 (7 tiers × 13 missions) | same |
| Rally points | 45 | same |
| **Total** | **203** | |

All 70 distinct tags present in real save files are reproduced by the registry
(`registry_test.py`).

---

## How the mission data was extracted

The mission tags are **data-driven**, living in a cooked DataTable rather than in
the executable — which is why an exe scan found all 56 skulls but zero mission
tags.

```
tool:       retoc v0.1.5  https://github.com/trumank/retoc
binary:     retoc_cli-x86_64-pc-windows-msvc.zip
sha256:     cc036b06ad3bdcf7003690b00d82719980c374e48a95bf0654f9959148d263aa
            (matches the publisher's .sha256 exactly)
container:  pakchunk0-Windows.utoc  (Compressed | Indexed, no encryption)
compression: Oodle
command:    retoc to-legacy --filter MissionProgression --version UE5_5 \
              --no-shaders <Paks dir> out
```

Two notes for anyone repeating this:

- Point `to-legacy` at the **Paks directory**, not a single `.utoc`. Targeting
  `pakchunk0` alone fails with `does not contain FIoChunkId { chunk_type:
  ScriptObjects }` — the script objects live in `global.utoc`.
- `retoc list` prints chunk IDs rather than asset paths for this container. To
  find asset names, scan the `.utoc` for ASCII strings directly; its directory
  index is uncompressed.

Raw output kept in `extract/mission_tags.json`; the generated registry is
`registry_data.py`.

---

## Skulls — 56

Recovered from `Blam.Skull.*` ASCII literals in the shipped executable. Native
gameplay tags are declared in C++, so their literals survive in the binary.

Confirmed end-to-end: `Blam.Skull.Iron` was written by this tool, the debug-menu
`Game.ini` was renamed away, and Iron appeared as unlocked in the game's own
Skulls UI. Evidence in `report.md`.

### Six are registered but hidden from the UI

After enabling all 56 and checking the in-game Skulls list, these six do not
appear:

```
CustomBlue   CustomRed   CustomYellow   EnduranceSpec   Foreign   Scarab
```

They are real registered tags — the game simply does not surface them, so they
are almost certainly development or variant entries. Setting them is harmless.
They stay in `SKULLS` because the game registers them, and are listed separately
as `HIDDEN_SKULLS`.

The other 50 all render correctly in the Skulls menu.

---

## Missions — 15 ids

```
a10  a15  a30  a50  b30  b40  c10  c20  c40  c45  d20  d40  e10  e20  e30
```

Ten match Halo: Combat Evolved's original scenario names, and `registry.py` uses
that mapping for display purposes. **Those names are not verified against this
game's localization data** — they are flagged `name_verified: False` and shown
with `?`. `a15`, `c45`, `e10`, `e20`, `e30` are new to this game; their names are
recorded as unknown rather than invented.

### Three genuine data quirks

These are in the shipped data, not parsing errors:

- **`a10` has 3 rally points but no completion tags at all.** It is the opening
  mission — it appears never to be tracked as "completed".
- **`a15` has 7 difficulty tiers but zero rally points.** No insertion points are
  defined for it.
- **`c40` and `c45` split unnaturally.** `c40` appears in six difficulty tiers but
  has no rally points and no unlock tag. `c45` appears only in `LASO`, but owns
  the 4 rally points and the unlock tag. Rally-point *textures* are named
  `T_RallyPoint_C40_*` while the insertion-point asset is
  `DA_C45_InsertionPoints`. This looks like a mid-development renumbering that
  left both ids alive. Both are kept.

Also: `unlock_` tags exist for only 11 of 15 missions — none for `a10`, `a15`,
`c40`, or `e10`.

---

## Difficulty tiers — 7, not 4

This is where inference would have failed worst. The real tiers:

```
Easy   Normal   Heroic   Legendary   LASO   Remix   Remix.Deathless
```

`LASO` (Legendary All Skulls On), `Remix`, and `Remix.Deathless` are entirely
additional completion tracks. Each covers the same 13 missions, so
7 × 13 = 91 completion tags.

Note `Remix.Deathless` has a **two-part tier name**, so the tag has an extra dot:

```
Blam.Progress.Mission.Completion.Remix.Deathless.b40
```

Any parser splitting on `.` and assuming `tier.mission` gets this wrong.

---

## Rally points — 45, all names recovered

The save keys rally points by **descriptive location names**, not by the
`Alpha`/`Bravo`/`Charlie` callsigns used for the UI textures. There is no
derivable mapping between the two — which is why these could not be guessed.

| Mission | Count | Insertion point names |
|---|---|---|
| a10 | 3 | `ins_a10_start`, `ins_a10_cafeteria`, `ins_a10_stairs` |
| a30 | 3 | `ins_a30_lz`, `ins_a30_cave`, `ins_a30_holdouts` |
| a50 | 3 | `ins_a50_area1`, `ins_a50_control`, `ins_a50_gravity_room` |
| b30 | 3 | `ins_b30_beach_lz`, `ins_b30_shaft_a_active`, `ins_b30_shaft_a_inactive` |
| b40 | 5 | `ins_b40_b1_start`, `ins_b40_b2_postchasm`, `ins_b40_b2_scorpion`, `ins_b40_b3_start`, `ins_b40_b4_start` |
| c10 | 3 | `ins_c10_level_a`, `ins_c10_level_b`, `ins_c10_swamp_a` |
| c20 | 3 | `ins_c20_floor1_start`, `ins_c20_floor2_start`, `ins_c20_floor3_start` |
| c45 | 4 | `ins_c45_section1` … `ins_c45_section4` |
| d20 | 3 | `ins_d20_section1`, `ins_d20_section4`, `ins_d20_section5` |
| d40 | 3 | `ins_d40_start`, `ins_d40_bridge`, `ins_d40_warthog` |
| e10 | 4 | `ins_e10_start`, `ins_e10_geneforge_start`, `ins_e10_main_lower_lab`, `ins_e10_rest_respite` |
| e20 | 4 | `ins_e20_start`, `ins_e20_pre_bridge`, `ins_e20_prison_start`, `ins_e20_settlement_end` |
| e30 | 4 | `ins_e30_start`, `ins_e30_grav_lift`, `ins_e30_space`, `ins_e30_transit_station` |

45 total — matching the 45 `T_RallyPoint_*` textures exactly, a useful
cross-check that nothing was missed.

`d20` skips `section2`/`section3`, which is what the shipped data says.

### One tag the game rejects

All 45 rally points were written and confirmed present in-game. On the next save,
the game wrote back **44** — it silently dropped:

```
Blam.Progress.Mission.InsertionPoints.ins_e30_space
```

So the game **validates and prunes** this list rather than storing it blindly.
`ins_e30_space` is defined in `DT_MissionProgressionGameplayTags` but the running
game refuses it — presumably a cut or conditional insertion point in the space
section of Bitter Harvest.

Consequences worth knowing:

- `status` will always read `44/45` for rally points after playing. That is the
  game's decision, not a failure. It is listed in `registry.GAME_PRUNED` and the
  status output labels it.
- Re-running `unlock.py all` re-adds it and the game drops it again. Harmless.
- This is also good news: it proves the game **actively curates** the tag list, so
  a wrong tag string cannot silently corrupt anything — it just gets discarded.

---

## What inference got wrong

Before extraction, 69 tags were built from a naming pattern. Recording the
result, because it is a good argument for extracting rather than guessing:

| | Inferred | Actual |
|---|---|---|
| Difficulty tiers | 4 | **7** — missed `LASO`, `Remix`, `Remix.Deathless` |
| Completion tags | 60 | **91** |
| Missions with completion | 15 | **13** — `a10` and `c45` have none |
| `unlock_` tags | 15 | **11** |
| Rally point names | 8 known | **45** |

The pattern would have written roughly 20 tags that do not exist while missing
39 real ones — every `LASO`, `Remix` and `Remix.Deathless` completion. The three
observed examples (`Easy.a15`, `Normal.a15`, `Heroic.a15`) happened to come from
the one part of the schema that *was* regular, which is exactly how a
plausible-looking wrong model survives a small sample.

Writing them would not have corrupted anything — unregistered tags are ignored —
but "unlock everything" would have silently under-delivered.

---

## Mission names — resolved

There are no `.locres` files in `pakchunk0`, so names came from two other places.

`DT_MissionRichPresence.uasset` holds exactly **13** names, in order:

```
PillarofAutumn  Halo  TruthandReconciliation  SilentCartographer
AssaultontheControlRoom  343GuiltySpark  Library  TwoBetrayals
Keyes  TheMaw  BoardingAction  TheMostDangerousGame  BitterHarvest
```

Thirteen names, and exactly thirteen missions carry completion tags — a 1:1 fit.
The last three are pinned **independently** by mission-code prefixes embedded in
asset names, which anchors the ordering rather than leaving it an assumption:

| Asset evidence | Mission |
|---|---|
| `LS_e10_BA_cin01_boarding`, `CIN_BattleChatter_E10_BA_cin01_boarding` | `e10` = **Boarding Action** |
| `e20_TMDG` prefixes | `e20` = **The Most Dangerous Game** |
| `e30_BH` prefixes, plus `COV_BIT_Int_Ship_Hydroponics_*` art | `e30` = **Bitter Harvest** |

So the three new missions in Campaign Evolved are **Boarding Action**, **The Most
Dangerous Game**, and **Bitter Harvest** — all three are classic Halo
*multiplayer map* names reused as campaign missions.

Internal codenames found in asset prefixes: `a15_ROAR`, `e10_BA`, `e20_TMDG`,
`e30_BH`.

### What this says about a10/a15 and c40/c45

`a15` gets **The Pillar of Autumn** by position in the rich-presence list, and
the supporting evidence is good: `a15` assets include
`HAS_AMB_BaseAir_A15_Int_Cov_BoardingPod` and `T_A15_covey_boarding_ship_CO` —
Covenant boarding a ship, which is precisely that mission.

That makes the `a10`/`a15` split legible: **a10 is the opening section** (3 rally
points, no completion tag) and **a15 is the mission proper** (7 difficulty tiers,
no rally points of its own). Same for `c40`/`c45` and Two Betrayals.

Names for the ten classic missions are marked `name_source: rich_presence` and
displayed with `?`, because their id assignment comes from list order rather than
a direct id-to-name link. `e10`/`e20`/`e30` are marked `asset_code` and carry no
`?`.

---

## Sources tried

| Source | Result |
|---|---|
| `HaloCampaignEvolved.exe`, ASCII scan | **56 skull tags.** No `Blam.Progress.*` |
| `HaloCampaignEvolved.exe`, UTF-16 scan | 166 `Blam.*` strings, all console variables |
| `HaloSimulation_tag_release.dll` | nothing relevant |
| `BlamData\preferences.dat` | no tag strings |
| `BlamData\autosave\*.film` (85 MB) | no tag strings |
| `pakchunk0-Windows.utoc` string scan | asset **names** — rally points, DataTables |
| `pakchunk0-Windows.ucas` via retoc | **the authoritative 147 mission tags** |
| Game log (`Meteorite.log`) | 4 lines; shipping build, no tag diagnostics |
