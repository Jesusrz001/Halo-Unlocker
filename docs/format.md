# `Progress.sav` file format

Halo: Campaign Evolved (Steam AppID 2806050) — Unreal Engine 5.5.4, internal
codename *Meteorite*.

    %LOCALAPPDATA%\Meteorite\Saved\SaveGames\Progress.sav

All offsets below are from the Phase 0 baseline capture: 4,883 bytes,
SHA256 `AF6EA016…5726B0`. All integers are little-endian.

---

## 1. Corrections to the UE4-era GVAS spec

This file uses the **UE 5.4+** tagged-property format. Several fields differ
from the widely-circulated UE4 layout. Each correction below was proved by
offset arithmetic that lands exactly on an independently-known boundary —
guessing any of them corrupts the file.

| Field | UE4-era spec | Actual (UE 5.5) | Proof |
|---|---|---|---|
| `FName` | `FString` + `int32 Number` | **bare `FString`**, no `Number` | `"GameProgression"` ends `0x73e`; the `"StructProperty"` length prefix *is* at `0x73e` — zero gap |
| Property type | single `FName` | **`FPropertyTypeName`** — a recursive tree | `StructProperty(BlamGameProgression(/Script/BlamGlue))`, param counts `1,1,0` |
| `Size` | `int64` | **`int32`** | `GameProgression.Size=179`; value starts `0x78f`, `0x78f+179=0x842`, exactly where its `None` terminator ends |
| `ArrayIndex` | always `int32` | **only when `HasArrayIndex` flag set** | absent on `TrainingBlobBitvectorLow[0]`, present on `[1]`; only that reading lands the next name at `0x9bc` |
| Struct GUID | always 16 bytes | **only when `HasPropertyGuid` flag set** | never present in this file |
| Trailing byte after tag | "terminator `0x00`" | **`EPropertyTagFlags` bitmask** | value `0x08` on tag containers, `0x10` on true bools, `0x01` on array elements |

Two fields are **not** in any published spec and are preserved verbatim rather
than interpreted:

- **`0x0729`** — a single `0x00` byte between `SaveGameClassName` and the first
  property tag. Meaning unidentified. The parser halts if it is ever non-zero.
- **`0x130f`–`0x1312`** — a 4-byte tail (`00000000`) after the root `None`
  terminator. Nested property lists have no such tail; only the root does.

---

## 2. Encodings

### FString

```
int32 Length
  Length  > 0 : Length bytes of ANSI/UTF-8, null-terminated (Length counts the null)
  Length  < 0 : |Length| UTF-16LE code units, null-terminated (count includes the null)
  Length == 0 : empty, no bytes follow
```

### FPropertyTypeName

```
FString Name
int32   ParamCount
FPropertyTypeName Params[ParamCount]      (recursive)
```

Rendered here as `Name(Param,Param)`. For a struct the parameters carry the
struct's own type name and its package path, which is how the parser learns a
struct is `GameplayTagContainer` from `/Script/GameplayTags`.

### EPropertyTagFlags (uint8)

| Bit | Name | Effect on the tag |
|---|---|---|
| `0x01` | `HasArrayIndex` | an `int32 ArrayIndex` follows |
| `0x02` | `HasPropertyGuid` | a 16-byte `FGuid` follows |
| `0x04` | `HasPropertyExtensions` | unhandled — parser halts |
| `0x08` | `HasBinaryOrNativeSerialize` | value uses the struct's native serializer, **not** a nested property list |
| `0x10` | `BoolTrue` | **this bit is the bool's value**; `BoolProperty` has `Size == 0` and no value bytes |
| `0x20` | `SkippedSerialize` | unhandled — parser halts |

---

## 3. Header

| Offset | Size | Field | Baseline value |
|---|---|---|---|
| `0x0000` | 4 | magic | `GVAS` |
| `0x0004` | 4 | `SaveGameFileVersion` | `3` |
| `0x0008` | 4 | `PackageFileUEVersion` | `522` |
| `0x000c` | 4 | `PackageFileUE5Version` | `1013` (present because version ≥ 3) |
| `0x0010` | 2 | `EngineVersion.Major` | `5` |
| `0x0012` | 2 | `EngineVersion.Minor` | `5` |
| `0x0014` | 2 | `EngineVersion.Patch` | `4` |
| `0x0016` | 4 | `EngineVersion.Changelist` | `2148581511` |
| `0x001a` | 44 | `EngineVersion.Branch` (FString, len 40) | `++Meteorite+Rel-i343-Meteorite-2606-CU2` |
| `0x0046` | 4 | `CustomVersionFormat` | `3` |
| `0x004a` | 4 | `CustomVersionsCount` | `85` |
| `0x004e` | 1700 | `CustomVersions[85]` — `{FGuid, int32}` × 85 | — |
| `0x06f2` | 55 | `SaveGameClassName` (FString, len 51) | `/Script/BlamEngine.BlamProgressLocalPlayerSaveGame` |
| `0x0729` | 1 | unidentified byte | `0x00` |

---

## 4. Property record

```
FString            Name                  -- "None" terminates the list
FPropertyTypeName  TypeName
int32              Size                  -- value bytes only, excludes this tag
uint8              Flags                 -- EPropertyTagFlags
int32              ArrayIndex            -- iff Flags & 0x01
FGuid              PropertyGuid          -- iff Flags & 0x02
byte               Value[Size]
```

Value interpretation:

- `BoolProperty` — `Size == 0`; value is `Flags & 0x10`.
- `IntProperty` — `Size == 4`; `int32`.
- `StructProperty` —
  - if `Flags & 0x08`: native serializer, dispatched on the struct type name.
  - otherwise: a **nested property record list**, itself `None`-terminated.

The parser asserts consumed bytes equal `Size` for every property and raises on
any type or native struct it does not implement. It never guesses.

### GameplayTagContainer (native serializer)

```
int32   Count
FString Tags[Count]
```

Tags are `FName`s written as bare strings because UE save games serialize
through `FObjectAndNameAsStringProxyArchive`, which converts every `FName` to an
`FString`. This is why the whole tag list is human-readable in a hex editor.

---

## 5. Property tree of this save

```
0x072a  GameProgression        StructProperty(BlamGameProgression(/Script/BlamGlue))   size=179
0x078f    Flags                StructProperty(BlamGameProgressionFlags(...))           size=74
0x07ef      bHasPreviouslyCompletedCalibration   BoolProperty   = True   (flags=BoolTrue)
0x0842  GameProfile            StructProperty(BlamGameProfile(/Script/BlamGlue))       size=421
0x089f    bPlayerTrainingValid                   BoolProperty   = True   (flags=BoolTrue)
0x08d2    PlayerTraining       StructProperty(BlamGameProfilePlayerTraining(...))      size=251
0x0940      TrainingBlobBitvectorLow             IntProperty    = 166721552
0x097a      TrainingBlobBitvectorLow[1]          IntProperty    = 8224    (flags=ArrayIndex)
0x09b8      TrainingBlobBitvectorHigh            IntProperty    = 166721552
0x09f3      TrainingBlobBitvectorHigh[1]         IntProperty    = 8224    (flags=ArrayIndex)
0x0a44  GameplayTags           StructProperty(GameplayTagContainer(/Script/GameplayTags))  size=1014  flags=NativeSerialize
0x0ea1  NotifiedGameplayTags   StructProperty(GameplayTagContainer(/Script/GameplayTags))  size=1014  flags=NativeSerialize
0x1306  None                   root terminator
0x130f  4-byte opaque tail
```

`TrainingBlobBitvectorLow/High` are static arrays of 2 `int32`. Note both
`Low` and `High` hold identical values (`166721552`, `8224`) in the baseline,
which suggests one is a redundant mirror. Not investigated — untouched by this
tool.

---

## 6. Where skull unlocks live

**`GameplayTags`** is the unlock ledger. It is a flat list of gameplay tags
mixing three concerns:

| Namespace | Baseline count | Meaning |
|---|---|---|
| `Blam.Skull.*` | 10 | unlocked skulls |
| `Blam.Progress.Mission.Completion.*` | 6 | missions finished, incl. per-difficulty |
| `Blam.Progress.Mission.InsertionPoints.*` | 8 | checkpoints/insertion points reached |

**`NotifiedGameplayTags`** is byte-identical to `GameplayTags` in the baseline.
It tracks which unlocks have already had their "new!" notification shown. The
tool keeps the two in sync by default; `enable-skull --notify` deliberately
omits the new tag from `NotifiedGameplayTags` so the game presents it as new.

An unlock is therefore **the presence of a string**, not a bit in a bitfield.
Unlocking is `append`, re-locking is `remove`. This is why edits are low-risk:
there is no packed layout to corrupt and no checksum over the tag list.

### The skull registry

A save lists only *unlocked* skulls, so it cannot tell you what else exists.
The full registry — **56 skulls** — was recovered by scanning
`Meteorite\Binaries\Win64\HaloCampaignEvolved.exe` for `Blam.Skull.*` string
literals (native gameplay tags declared in C++ leave their literals in the
binary). That list is embedded in `progress_modifier.py` as `KNOWN_SKULLS`.

Both the classic Halo skulls (`Iron`, `BlackEye`, `ToughLuck`, `Catch`, `Fog`,
`Famine`, `Thunderstorm`, `Tilt`, `Mythic`, `Blind`, `EyePatch`,
`GruntBirthdayParty`, `IWHBYD`, `Cowbell`, `Assassin`, `Bandana`, `Boom`,
`Envy`, `Ghost`, `GruntFuneral`, `Pinata`, `Recession`, `Scarab`,
`Malfunction`) and Campaign Evolved additions (`Riskrun`, `Adaptation`,
`SporeVisibility`, `NightVision`, `LightsOut`, `GiveAndTake`, `Armistice`,
`Magnified`, `Reload`, `ThirdPerson`, `FloorIsLava`, `BondedPair`,
`JohnnyAmmoTree`, `BootsOffTheGround`, `StowAndGrow`, `TheyComeBack`,
`ThatsJustWrong`, `HipFire`, `Leadhead`, `Masterblaster`, `Temperamental`,
`Efficient`, `EnduranceSpec`, `Foreign`, `Jacked`, `Swarm`, `Pop`, `Anger`,
`SoAngry`, `CustomRed`, `CustomBlue`, `CustomYellow`) are present.

Human-readable names are produced mechanically by splitting CamelCase
(`GruntBirthdayParty` → `Grunt Birthday Party`). The game's *localized* display
strings and descriptions live in `.locres` files inside the IoStore containers
(`Meteorite\Content\Paks\*.ucas`), which need an Oodle-capable extractor to
read; they were not extracted. The tag IDs are authoritative regardless.

---

## 7. `CoreSave_0.sav` is a different format

The sibling save (283,101 bytes) begins with magic **`HALO`**, not `GVAS`. It is
a native Blam save, not an Unreal `USaveGame`, and this parser correctly refuses
it. Unreal-side progression/unlocks and Blam-side campaign checkpoint state are
separate systems — consistent with unlocks living in `Progress.sav`.
