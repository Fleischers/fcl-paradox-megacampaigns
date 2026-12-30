# FCL1 Imperator Legacy

Shared companion submod for the **FCL1** megacampaign (`FCL1_core-export` + `FCL1_bloodlines`), carrying over enduring legacies from Game 1 (*Imperator: Rome*) into Game 2 (*Crusader Kings III* 1.19).

## Contents

- **Great Wonders Import (`fcl1_imperator_wonders_*`):** 50 completed Great Works extracted from the final Imperator: Rome save (`FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome`) and placed as balanced CK3 special buildings with zero Holy Site or special building slot collisions, including mid-campaign save compatibility.
  - All filenames, building keys, effects, events, and localization files are strictly prefixed `fcl1_imperator_wonders_*` so this submod shares cleanly with Handover 05 (`fcl1_imperator_artifacts_*`).

## Installation

1. Copy `FCL1_imperator-legacy.mod` into `%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\`.
2. Enable **FCL1 Imperator Legacy** in your Paradox Launcher playset **after** `FCL1 core export` and `FCL1 Bloodlines`.
3. Works on both new games (`on_game_start_after_lobby`) and ongoing mid-campaign saves (`yearly_global_pulse`, fires once via global variable `fcl1_imperator_wonders_placed`).

## Asset Verification (CK3 1.19)

All 51 building definitions in `common/buildings/fcl1_imperator_wonders_buildings.txt` use the following unique `type_icon` and `pdxmesh` identifiers:

- **`type_icon` (9):**
  - `icon_structure_aurelian_walls.dds`
  - `icon_structure_colosseum.dds`
  - `icon_structure_dome_of_the_rock.dds`
  - `icon_structure_palace_of_aachen.dds`
  - `icon_structure_parthenon_theotokos.dds`
  - `icon_structure_pyramids.dds`
  - `icon_structure_stonehenge.dds`
  - `icon_structure_tower_of_london.dds`
  - `icon_structure_university.dds`
- **`pdxmesh` (9):**
  - `building_special_aurelian_walls_mesh`
  - `building_special_colosseum_mesh`
  - `building_special_dome_of_the_rock_mesh`
  - `building_special_palace_of_aachen_mesh`
  - `building_special_pyramids_giza_mesh`
  - `building_special_stonehenge_mesh`
  - `building_special_tower_of_london_mesh`
  - `building_special_university_mesh`
  - `ep3_monument_parthenon_01_b_mesh` *(Roads to Power / EP3 monument mesh; verify presence if running without EP3)*

Run this 1-line PowerShell check against a local Windows CK3 1.19 install to confirm every `type_icon` and `pdxmesh` exists in `game/common/buildings/00_special_buildings.txt` (or split files under `game/common/buildings/`):

```powershell
$ck3 = "C:\Program Files (x86)\Steam\steamapps\common\Crusader Kings III\game"; $txt = (Get-ChildItem "$ck3\common\buildings" -Filter *.txt -Recurse | Get-Content -Raw) -join "`n"; 'icon_structure_aurelian_walls.dds','icon_structure_colosseum.dds','icon_structure_dome_of_the_rock.dds','icon_structure_palace_of_aachen.dds','icon_structure_parthenon_theotokos.dds','icon_structure_pyramids.dds','icon_structure_stonehenge.dds','icon_structure_tower_of_london.dds','icon_structure_university.dds','building_special_aurelian_walls_mesh','building_special_colosseum_mesh','building_special_dome_of_the_rock_mesh','building_special_palace_of_aachen_mesh','building_special_pyramids_giza_mesh','building_special_stonehenge_mesh','building_special_tower_of_london_mesh','building_special_university_mesh','ep3_monument_parthenon_01_b_mesh' | ForEach-Object { [pscustomobject]@{ Asset = $_; Found = $txt.Contains($_) } }
```

## Shared-Submod Merge Note

When merging Handover 05 (Imperator Artifacts) and Handover 06 (Imperator Great Wonders) into `FCL1_imperator-legacy`, reconcile `CHANGELOG.md` and `README.md` to list both modules.
