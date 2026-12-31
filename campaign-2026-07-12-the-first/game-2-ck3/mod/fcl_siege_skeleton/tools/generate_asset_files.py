"""
Generates:
  1. gfx/models/units/entity_links/00_army_entity_links.txt
  2. gfx/models/units/infantry/fcl_siege_skeleton/fcl_siege_skeleton.asset

All 42 vanilla CK3 1.19 cultural/tier army entities are wrapped so that:
  - Every non-siege state delegates seamlessly to the original vanilla cultural soldier.
  - `besiege` (and `siege_won`) spawns `fcl_siege_skeleton_entity` playing the vanilla
    shield-banging siege animation (`../animations/infantry_01_besiege.anim`).
"""

import os

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
MOD_ROOT = os.path.dirname(TOOLS_DIR)

ARMY_LINKS_PATH = os.path.join(MOD_ROOT, "gfx", "models", "units", "entity_links", "00_army_entity_links.txt")
ASSET_PATH = os.path.join(MOD_ROOT, "gfx", "models", "units", "infantry", "fcl_siege_skeleton", "fcl_siege_skeleton.asset")

os.makedirs(os.path.dirname(ARMY_LINKS_PATH), exist_ok=True)
os.makedirs(os.path.dirname(ASSET_PATH), exist_ok=True)

# Verified verbatim from CK3 1.19.0.6 game/gfx/models/units/entity_links/00_army_entity_links.txt
VANILLA_SETS = [
    # (comment, link_prefix, gfx_culture, dlc_flag, entity_prefix)
    ("Western", "western_army", "western_unit_gfx", None, "unit_western_infantry"),
    ("MENA Middle East, North Africa", "mena_army", "mena_unit_gfx", None, "unit_mena_infantry"),
    ("Eastern, Byzantine", "eastern_army", "eastern_unit_gfx", None, "unit_byzantine_infantry"),
    ("Northern", "northern_army", "northern_unit_gfx", None, "unit_northern_pagan_infantry"),
    ("Indian", "indian_army", "indian_unit_gfx", None, "unit_indian_infantry"),
    ("Turko-Mongol", "turkomongol_army", "mongol_unit_gfx", None, "unit_turko_mongol_infantry"),
    ("Sub Saharan", "sub_saharan_army", "sub_sahran_unit_gfx", None, "unit_sub_saharan_infantry"),
    ("FP1 - Northern Lords", "fp1_army", "norse_unit_gfx", "the_northern_lords", "unit_fp1_infantry"),
    ("FP2 - Iberian Christian", "fp2_army_christian", "iberian_christian_unit_gfx", "the_fate_of_iberia", "unit_fp2_iberian_christian_infantry"),
    ("FP2 - Iberian Muslim", "fp2_army_muslim", "iberian_muslim_unit_gfx", "the_fate_of_iberia", "unit_fp2_iberian_muslim_infantry"),
    ("FP3 - Iranian", "fp3_army", "iranian_unit_gfx", None, "unit_fp3_iranian_infantry"),
    ("CCP7 - Emishi Ainu", "ccp_emishi_army", "emishi_unit_gfx", "north_pacific_attire", "unit_ccp_emishi_infantry"),
    ("TGP - Japanese", "tgp_japanese_army", "japanese_unit_gfx", None, "unit_tgp_japanese_infantry"),
    ("TGP - Chinese", "tgp_chinese_army", "chinese_unit_gfx", None, "unit_tgp_chinese_infantry"),
]


def write_army_links():
    lines = [
        "# Siege Skeleton (fcl_siege_skeleton) - Checksum-safe army entity links (CK3 1.19.*)",
        "# Routes all 42 vanilla cultural/tier infantry entities through lightweight wrappers",
        "# that keep vanilla soldiers in all normal states and swap ONLY `besiege` / `siege_won`",
        "# to `fcl_siege_skeleton_entity`.",
        "#",
        "# Quick debug tip: to preview the skeleton on EVERY army state (idle/move/etc.),",
        "# temporarily replace `fcl_wrap_unit_western_infantry_01_entity` with `fcl_siege_skeleton_entity`.",
        "",
        "@tier2_quality = 2",
        "@tier3_quality = 4",
        "",
        "fallback_army_01 = {",
        "\ttype = army",
        "\tentity = fcl_wrap_unit_western_infantry_01_entity",
        "}",
        "",
        "fallback_army_02 = {",
        "\ttype = army",
        "\tentity = fcl_wrap_unit_western_infantry_02_entity",
        "\tquality_fallback = @tier2_quality",
        "}",
        "",
        "fallback_army_03 = {",
        "\ttype = army",
        "\tentity = fcl_wrap_unit_western_infantry_03_entity",
        "\tquality_fallback = @tier3_quality",
        "}",
        "",
    ]

    for comment, lpfx, gfxc, dlc, epfx in VANILLA_SETS:
        lines.append(f"# {comment}")
        lines.append("")
        for tier in (1, 2, 3):
            lines.append(f"{lpfx}_0{tier} = {{")
            lines.append("\ttype = army")
            if dlc:
                lines.append(f"\trequires_dlc_flag = {dlc}")
            if tier == 2:
                lines.append("\tquality = @tier2_quality")
            elif tier == 3:
                lines.append("\tquality = @tier3_quality")
            lines.append(f"\tgraphical_cultures = {{ {gfxc} }}")
            lines.append(f"\tentity = fcl_wrap_{epfx}_0{tier}_entity")
            lines.append("}")
            lines.append("")

    # UTF-8 with BOM (prevents CK3 lexer.cpp missing-BOM warnings)
    with open(ARMY_LINKS_PATH, "w", encoding="utf-8-sig", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"[ASSET] Wrote {ARMY_LINKS_PATH}")


def build_wrapper_entity(vanilla_entity):
    """Build a zero-visible-mesh wrapper entity that swaps ONLY besiege/siege_won to the skeleton."""
    # States delegated verbatim to the original cultural infantry entity:
    # (state_name, extra_lines)
    pass_through_states = [
        ("idle", []),
        ("spawn", ["\t\tlooping = no"]),
        ("defeated", ["\t\tlooping = no", "\t\tstate_time = 3.33", "\t\tnext_state = move_retreat"]),
        ("disband", ["\t\tlooping = no"]),
        ("gather", []),
        ("move", []),
        ("move_attack", ["\t\tlooping = no", "\t\tstate_time = 0.85", "\t\tnext_state = move_attack_continue"]),
        ("move_attack_continue", []),
        ("move_retreat", []),
        ("combat_won", ["\t\tlooping = no", "\t\tstate_time = 5.53", "\t\tnext_state = idle"]),
        ("idle_sick", []),
        ("move_sick", []),
        # Combat states driven by combat_control_entity
        ("even_offensive_seq_1", []),
        ("even_defensive_seq_1", []),
        ("winlose_offensive_seq_1", []),
        ("winlose_defensive_seq_1", []),
        ("pursuit_offensive_seq_1", []),
        ("pursuit_defensive_seq_1", []),
        ("even_winlose_tx_offensive_1", []),
        ("winlose_even_tx_offensive_1", []),
        ("even_winlose_tx_defensive_1", []),
        ("winlose_even_tx_defensive_1", []),
    ]

    out = [
        "entity = {",
        f'\tname = "fcl_wrap_{vanilla_entity}"',
        '\tpdxmesh = "fcl_siege_skeleton_collider_mesh"',
        '\tdefault_state = "idle"',
        "",
    ]

    for st_name, extras in pass_through_states:
        out.append("\tstate = {")
        out.append(f'\t\tname = "{st_name}"')
        out.extend(extras)
        out.append(f'\t\tstart_event = {{ node = root entity = "{vanilla_entity}" state = "{st_name}" attachment_id = "unit_body" }}')
        out.append("\t}")

    # Besiege state -> Skyrim-style Siege Skeleton!
    out.extend([
        "\tstate = {",
        '\t\tname = "besiege"',
        '\t\tstart_event = { node = root entity = "fcl_siege_skeleton_entity" state = "besiege" attachment_id = "unit_body" }',
        "\t}",
        "\tstate = {",
        '\t\tname = "siege_won"',
        "\t\tlooping = no",
        "\t\tstate_time = 5.66",
        "\t\tnext_state = idle",
        '\t\tstart_event = { node = root entity = "fcl_siege_skeleton_entity" state = "siege_won" attachment_id = "unit_body" }',
        "\t}",
        "}",
        "",
    ])
    return "\n".join(out)


def write_skeleton_asset():
    header = '''# Siege Skeleton (fcl_siege_skeleton) - CK3 1.19.* Cosmetic Unit & Wrapper Entities
# Strictly inside gfx/ (no common/ or localization/ edits -> 100% MP checksum-safe).

# =============================================================================
# 1. Invisible Collider Mesh (used by fcl_wrap_* wrappers so armies stay clickable)
# =============================================================================
pdxmesh = {
\tname = "fcl_siege_skeleton_collider_mesh"
\tfile = "fcl_siege_skeleton_collider.mesh"
\tscale = 0.06
\tcull_distance = 3000
}

# =============================================================================
# 2. Siege Skeleton Warrior Mesh & Entity
# =============================================================================
pdxmesh = {
\tname = "fcl_siege_skeleton_mesh"
\tfile = "fcl_siege_skeleton.mesh"
\tscale = 0.06
\tcull_distance = 3000

\t# Vanilla CK3 1.19 idle/victory + custom 6.92s beat-synced besiege animation (exact 61-bone THE_RIG skeleton)
\tanimation = { id = "idle_base_animation"          type = "../animations/infantry_01_idle_base.anim" }
\tanimation = { id = "besiege_animation"            type = "fcl_siege_skeleton_besiege.anim" }
\tanimation = { id = "victorious_siege_animation"   type = "../animations/infantry_01_victorious_siege.anim" }

\tmeshsettings = {
\t\tname = "fcl_siege_skeletonShape"
\t\tindex = 0
\t\ttexture_diffuse = "fcl_siege_skeleton_diffuse.dds"
\t\ttexture_normal = "fcl_siege_skeleton_normal.dds"
\t\ttexture_specular = "fcl_siege_skeleton_properties.dds"
\t\tshader = "standard"
\t\tshader_file = "gfx/FX/pdxmesh.shader"
\t\tadditional_shader_defines = {
\t\t\t"MAP_LIGHTING_HACK"
\t\t}
\t}
}

entity = {
\tname = "fcl_siege_skeleton_entity"
\tpdxmesh = "fcl_siege_skeleton_mesh"
\tdefault_state = "besiege"

\tstate = {
\t\tname = "idle"
\t\tanimation = "idle_base_animation"
\t\tstart_event = { node = Left_hand_node_1 entity = "fcl_siege_skeleton_shield_entity" }
\t\tstart_event = { node = Right_hand_node_1 entity = "fcl_siege_skeleton_weapon_entity" }
\t}

\tstate = {
\t\tname = "besiege"
\t\tanimation = "besiege_animation"
\t\tstart_event = { node = Right_hand_node_1 entity = "fcl_siege_skeleton_weapon_entity" }
\t\tstart_event = { node = Left_hand_node_1 entity = "fcl_siege_skeleton_shield_entity" }
\t\t# FCL_AUDIO_HOOK_START (managed by tools/build_audio.ps1)
\t\t# Active by default: vanilla siege shield-bang SFX (safe until one-shot FMOD bank is built on Windows).
\t\t# Run tools/build_audio.ps1 -ActivateAudio on Windows (FMOD Studio 2.02.xx) to compile & activate the custom event below.
\t\tevent = { time = 0.0 soundparameter = { "tier_unit_armourlayer_fullplate" = 0.0 } soundparameter = { "props_wood_metal" = 1.0 } sound = { soundeffect = "event:/SFX/Animations/Units/Infantry/sfx_anim_unit_infantry_besiege" } }
\t\t# event = { time = 0.0 sound = { soundeffect = "event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege" } }
\t\t# FCL_AUDIO_HOOK_END
\t}

\tstate = {
\t\tname = "siege_won"
\t\tanimation = "victorious_siege_animation"
\t\tlooping = no
\t\tnext_state = idle
\t\tstart_event = { node = Left_hand_node_1 entity = "fcl_siege_skeleton_shield_entity" }
\t\tstart_event = { node = Right_hand_node_1 entity = "fcl_siege_skeleton_weapon_entity" life = 5.66 }
\t\tevent = { time = 0.0 soundparameter = { "tier_unit_armourlayer_fullplate" = 0.0 } soundparameter = { "props_wood_metal" = 1.0 } sound = { soundeffect = "event:/SFX/Animations/Units/Infantry/sfx_anim_unit_infantry_victorious_siege" } }
\t}
}

# =============================================================================
# 3. Battered Ancient Nord Round Shield (Left_hand_node_1)
# =============================================================================
pdxmesh = {
\tname = "fcl_siege_skeleton_shield_mesh"
\tfile = "fcl_siege_skeleton_shield.mesh"

\tmeshsettings = {
\t\tname = "fcl_siege_skeleton_shieldShape"
\t\tindex = 0
\t\ttexture_diffuse = "fcl_siege_skeleton_weapons_diffuse.dds"
\t\ttexture_normal = "fcl_siege_skeleton_weapons_normal.dds"
\t\ttexture_specular = "fcl_siege_skeleton_weapons_properties.dds"
\t\tshader = "standard"
\t\tshader_file = "gfx/FX/pdxmesh.shader"
\t\tadditional_shader_defines = {
\t\t\t"MAP_LIGHTING_HACK"
\t\t}
\t}
}

entity = {
\tname = "fcl_siege_skeleton_shield_entity"
\tpdxmesh = "fcl_siege_skeleton_shield_mesh"
\tscale = 0.06
}

# =============================================================================
# 4. Notched Ancient Nord War-Axe (Right_hand_node_1)
# =============================================================================
pdxmesh = {
\tname = "fcl_siege_skeleton_weapon_mesh"
\tfile = "fcl_siege_skeleton_weapon.mesh"

\tmeshsettings = {
\t\tname = "fcl_siege_skeleton_weaponShape"
\t\tindex = 0
\t\ttexture_diffuse = "fcl_siege_skeleton_weapons_diffuse.dds"
\t\ttexture_normal = "fcl_siege_skeleton_weapons_normal.dds"
\t\ttexture_specular = "fcl_siege_skeleton_weapons_properties.dds"
\t\tshader = "standard"
\t\tshader_file = "gfx/FX/pdxmesh.shader"
\t\tadditional_shader_defines = {
\t\t\t"MAP_LIGHTING_HACK"
\t\t}
\t}
}

entity = {
\tname = "fcl_siege_skeleton_weapon_entity"
\tpdxmesh = "fcl_siege_skeleton_weapon_mesh"
\tscale = 0.06
}

# =============================================================================
# 5. Besiege-Only Cultural Infantry Wrappers (all 42 vanilla CK3 1.19 units)
# =============================================================================
'''

    blocks = [header]
    for _, _, _, _, epfx in VANILLA_SETS:
        for tier in (1, 2, 3):
            blocks.append(build_wrapper_entity(f"{epfx}_0{tier}_entity"))

    with open(ASSET_PATH, "w", encoding="utf-8-sig", newline="\n") as f:
        f.write("\n".join(blocks))
    print(f"[ASSET] Wrote {ASSET_PATH} (42 cultural wrappers + skeleton + shield + axe)")


if __name__ == "__main__":
    write_army_links()
    write_skeleton_asset()
