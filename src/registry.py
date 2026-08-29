#!/usr/bin/env python3
"""Registry of unlockable gameplay tags, with provenance for every entry.

Confidence levels:
  VERIFIED  - exact tag string read out of the game's own files
  OBSERVED  - exact tag string seen in a real save file
  INFERRED  - built from a naming pattern, not read verbatim (none remain)

Mission and rally-point tags come from registry_data.py, generated from
DT_MissionProgressionGameplayTags.uasset extracted with retoc. Skull tags come
from Blam.Skull.* literals in HaloCampaignEvolved.exe. Nothing is inferred.
"""

from __future__ import annotations

import registry_data

VERIFIED = "verified"
OBSERVED = "observed"
INFERRED = "inferred"

SKULL_PREFIX = "Blam.Skull."
COMPLETION_PREFIX = registry_data.COMPLETION_PREFIX
INSERTION_PREFIX = registry_data.INSERTION_PREFIX

# Recovered from Blam.Skull.* ASCII literals in HaloCampaignEvolved.exe.
# Confirmed in-game: writing Blam.Skull.Iron unlocked Iron in the vanilla UI.
SKULLS = [
    "Adaptation", "Anger", "Armistice", "Assassin", "Bandana", "BlackEye",
    "Blind", "BondedPair", "Boom", "BootsOffTheGround", "Catch", "Cowbell",
    "CustomBlue", "CustomRed", "CustomYellow", "Efficient", "EnduranceSpec",
    "Envy", "EyePatch", "Famine", "FloorIsLava", "Fog", "Foreign", "Ghost",
    "GiveAndTake", "GruntBirthdayParty", "GruntFuneral", "HipFire", "IWHBYD",
    "Iron", "Jacked", "JohnnyAmmoTree", "Leadhead", "LightsOut", "Magnified",
    "Malfunction", "Masterblaster", "Mythic", "NightVision", "Pinata", "Pop",
    "Recession", "Reload", "Riskrun", "Scarab", "SoAngry", "SporeVisibility",
    "StowAndGrow", "Swarm", "Temperamental", "ThatsJustWrong", "TheyComeBack",
    "ThirdPerson", "Thunderstorm", "Tilt", "ToughLuck",
]

# Registered as tags but absent from the in-game Skulls list, confirmed by
# direct observation after enabling all 56. Harmless to set; they simply do
# not appear. Kept in SKULLS because the game does register them.
HIDDEN_SKULLS = [
    "CustomBlue", "CustomRed", "CustomYellow",
    "EnduranceSpec", "Foreign", "Scarab",
]

DIFFICULTIES = sorted(registry_data.DIFFICULTY_TIERS)

MISSION_IDS = registry_data.MISSION_IDS

# Rally point callsigns from T_RallyPoint_<ID>_<Callsign>.uasset names in
# pakchunk0-Windows.utoc. These are UI textures; the save keys rally points by
# the descriptive insertion-point names in registry_data.INSERTION_POINTS.
RALLY_CALLSIGNS = {
    "a10": ["Alpha", "Bravo", "Charlie"],
    "a30": ["Alpha", "Bravo", "Charlie"],
    "a50": ["Alpha", "Bravo", "Charlie"],
    "b30": ["Alpha", "Bravo", "Charlie"],
    "b40": ["Alpha", "Bravo", "Charlie", "Delta", "Echo"],
    "c10": ["Alpha", "Bravo", "Charlie"],
    "c20": ["Alpha", "Bravo", "Charlie"],
    "c40": ["Alpha", "Bravo", "Charlie", "Delta"],
    "d20": ["Alpha", "Bravo", "Charlie"],
    "d40": ["Alpha", "Bravo", "Foxtrot"],
    "e10": ["Alpha", "Bravo", "Charlie", "Delta"],
    "e20": ["Alpha", "Bravo", "Charlie", "Delta"],
    "e30": ["Alpha", "Bravo", "Charlie", "Delta"],
}

# Mission names. DT_MissionRichPresence.uasset lists exactly 13 names, in order,
# matching the 13 missions that have completion tags. The last three are pinned
# independently by mission-code prefixes in asset names (e10_BA, e20_TMDG,
# e30_BH), which anchors the ordering for the rest.
#
# name_source:
#   asset_code     - mission id and name tied together by an asset name prefix
#   rich_presence  - name is in DT_MissionRichPresence; id assigned by list order
#   unknown        - no name found
_MISSION_NAMES = {
    "a10": ("The Pillar of Autumn", "rich_presence"),
    "a15": ("The Pillar of Autumn", "rich_presence"),
    "a30": ("Halo", "rich_presence"),
    "a50": ("Truth and Reconciliation", "rich_presence"),
    "b30": ("The Silent Cartographer", "rich_presence"),
    "b40": ("Assault on the Control Room", "rich_presence"),
    "c10": ("343 Guilty Spark", "rich_presence"),
    "c20": ("The Library", "rich_presence"),
    "c40": ("Two Betrayals", "rich_presence"),
    "c45": ("Two Betrayals", "rich_presence"),
    "d20": ("Keyes", "rich_presence"),
    "d40": ("The Maw", "rich_presence"),
    "e10": ("Boarding Action", "asset_code"),
    "e20": ("The Most Dangerous Game", "asset_code"),
    "e30": ("Bitter Harvest", "asset_code"),
}

# Internal mission codenames seen in asset name prefixes.
MISSION_CODES = {
    "a15": "ROAR",
    "e10": "BA",
    "e20": "TMDG",
    "e30": "BH",
}

MISSIONS = {
    mid: {
        "display_name": _MISSION_NAMES.get(mid, (None, "unknown"))[0],
        "name_source": _MISSION_NAMES.get(mid, (None, "unknown"))[1],
        "name_verified": _MISSION_NAMES.get(mid, (None, "unknown"))[1] == "asset_code",
        "code": MISSION_CODES.get(mid),
        "rally": RALLY_CALLSIGNS.get(mid, []),
        "insertion_points": registry_data.INSERTION_POINTS.get(mid, []),
        "difficulty_tiers": sorted(
            t for t, ms in registry_data.DIFFICULTY_TIERS.items() if mid in ms
        ),
        "has_unlock_tag": f"unlock_{mid}" in registry_data.UNLOCK_LEAVES,
    }
    for mid in MISSION_IDS
}


# Tags the game itself strips out when it next writes the save. They exist in
# DT_MissionProgressionGameplayTags but the game rejects them, so a save can
# never hold them and `status` will always show them as missing. Observed
# directly: written with all 203 tags, the game saved back 202.
GAME_PRUNED = {
    f"{INSERTION_PREFIX}ins_e30_space",
}


def skull_tag(leaf: str) -> str:
    return f"{SKULL_PREFIX}{leaf}"


def insertion_tag(leaf: str) -> str:
    return f"{INSERTION_PREFIX}{leaf}"


def all_skull_tags() -> list[tuple[str, str]]:
    return [(skull_tag(s), VERIFIED) for s in SKULLS]


def all_unlock_tags() -> list[tuple[str, str]]:
    return [(f"{COMPLETION_PREFIX}{leaf}", VERIFIED)
            for leaf in registry_data.UNLOCK_LEAVES]


def all_completion_tags() -> list[tuple[str, str]]:
    out = []
    for tier, missions in sorted(registry_data.DIFFICULTY_TIERS.items()):
        for mid in missions:
            out.append((f"{COMPLETION_PREFIX}{tier}.{mid}", VERIFIED))
    return out

def laso_completion_tags() -> list[tuple[str, str]]:
    return [
        (f"{COMPLETION_PREFIX}LASO.{mid}", VERIFIED)
        for mid in registry_data.DIFFICULTY_TIERS["LASO"]
    ]


def all_insertion_tags() -> list[tuple[str, str]]:
    out = []
    for mid in sorted(registry_data.INSERTION_POINTS):
        for leaf in registry_data.INSERTION_POINTS[mid]:
            out.append((insertion_tag(leaf), VERIFIED))
    return out


GROUPS = {
    "skulls": ("Skulls", all_skull_tags),
    "missions": ("Mission unlocks", all_unlock_tags),
    "difficulties": ("Difficulty completions", all_completion_tags),
    "rally": ("Rally points", all_insertion_tags),
}


def group_tags(name: str) -> list[tuple[str, str]]:
    if name not in GROUPS:
        raise KeyError(name)
    return GROUPS[name][1]()


def all_tags() -> list[tuple[str, str]]:
    out = []
    for group in GROUPS:
        out.extend(group_tags(group))
    return out


def rally_point_count() -> int:
    return sum(len(v) for v in registry_data.INSERTION_POINTS.values())
