"""Authoritative unlock data extracted from the game's own files.

GENERATED - do not hand-edit. Source:
  DT_MissionProgressionGameplayTags.uasset
  extracted from pakchunk0-Windows.utoc with retoc v0.1.5

Every string here was read verbatim out of the shipped DataTable.
"""

from __future__ import annotations

COMPLETION_PREFIX = 'Blam.Progress.Mission.Completion.'
INSERTION_PREFIX = 'Blam.Progress.Mission.InsertionPoints.'

DIFFICULTY_TIERS = {
    'Easy': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'd20', 'd40', 'e10', 'e20', 'e30'],
    'Heroic': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'd20', 'd40', 'e10', 'e20', 'e30'],
    'LASO': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c45', 'd20', 'd40', 'e10', 'e20', 'e30'],
    'Legendary': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'd20', 'd40', 'e10', 'e20', 'e30'],
    'Normal': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'd20', 'd40', 'e10', 'e20', 'e30'],
    'Remix': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'd20', 'd40', 'e10', 'e20', 'e30'],
    'Remix.Deathless': ['a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'd20', 'd40', 'e10', 'e20', 'e30'],
}

UNLOCK_LEAVES = [
    'unlock_a30',
    'unlock_a50',
    'unlock_b30',
    'unlock_b40',
    'unlock_c10',
    'unlock_c20',
    'unlock_c45',
    'unlock_d20',
    'unlock_d40',
    'unlock_e20',
    'unlock_e30',
]

INSERTION_POINTS = {
    'a10': ['ins_a10_cafeteria', 'ins_a10_stairs', 'ins_a10_start'],
    'a30': ['ins_a30_cave', 'ins_a30_holdouts', 'ins_a30_lz'],
    'a50': ['ins_a50_area1', 'ins_a50_control', 'ins_a50_gravity_room'],
    'b30': ['ins_b30_beach_lz', 'ins_b30_shaft_a_active', 'ins_b30_shaft_a_inactive'],
    'b40': ['ins_b40_b1_start', 'ins_b40_b2_postchasm', 'ins_b40_b2_scorpion', 'ins_b40_b3_start', 'ins_b40_b4_start'],
    'c10': ['ins_c10_level_a', 'ins_c10_level_b', 'ins_c10_swamp_a'],
    'c20': ['ins_c20_floor1_start', 'ins_c20_floor2_start', 'ins_c20_floor3_start'],
    'c45': ['ins_c45_section1', 'ins_c45_section2', 'ins_c45_section3', 'ins_c45_section4'],
    'd20': ['ins_d20_section1', 'ins_d20_section4', 'ins_d20_section5'],
    'd40': ['ins_d40_bridge', 'ins_d40_start', 'ins_d40_warthog'],
    'e10': ['ins_e10_geneforge_start', 'ins_e10_main_lower_lab', 'ins_e10_rest_respite', 'ins_e10_start'],
    'e20': ['ins_e20_pre_bridge', 'ins_e20_prison_start', 'ins_e20_settlement_end', 'ins_e20_start'],
    'e30': ['ins_e30_grav_lift', 'ins_e30_space', 'ins_e30_start', 'ins_e30_transit_station'],
}

MISSION_IDS = ['a10', 'a15', 'a30', 'a50', 'b30', 'b40', 'c10', 'c20', 'c40', 'c45', 'd20', 'd40', 'e10', 'e20', 'e30']
