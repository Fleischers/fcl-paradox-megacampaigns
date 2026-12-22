# FCL1 Imperator Legacy

Shared companion submod for the **FCL1** megacampaign (`FCL1_core-export` + `FCL1_bloodlines`), carrying over enduring legacies from Game 1 (*Imperator: Rome*) into Game 2 (*Crusader Kings III* 1.19).

## Contents

- **Great Wonders Import (`fcl1_imperator_wonders_*`):** 50 completed Great Works extracted from the final Imperator: Rome save (`FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome`) and placed as balanced CK3 special buildings with zero Holy Site or special building slot collisions, including mid-campaign save compatibility.
  - All filenames, building keys, effects, events, and localization files are strictly prefixed `fcl1_imperator_wonders_*` so this submod shares cleanly with Handover 05 (`fcl1_imperator_artifacts_*`).

## Installation

1. Copy `FCL1_imperator-legacy.mod` into `%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\`.
2. Enable **FCL1 Imperator Legacy** in your Paradox Launcher playset **after** `FCL1 core export` and `FCL1 Bloodlines`.
3. Works on both new games (`on_game_start_after_lobby`) and ongoing mid-campaign saves (`yearly_global_pulse`, fires once via global variable `fcl1_imperator_wonders_placed`).

## Shared-Submod Merge Note

When merging Handover 05 (Imperator Artifacts) and Handover 06 (Imperator Great Wonders) into `FCL1_imperator-legacy`, reconcile `CHANGELOG.md` and `README.md` to list both modules.
