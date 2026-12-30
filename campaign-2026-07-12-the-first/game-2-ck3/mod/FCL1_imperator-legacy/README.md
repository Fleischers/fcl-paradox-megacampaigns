# FCL1 Imperator Legacy

Companion CK3 `1.19 'Scribe'` submod carrying forward tangible legacy from Game 1 (*Imperator: Rome*) into Game 2 (*Crusader Kings III*) for the `FCL1` megacampaign.

This submod is shared between:
- **Artifacts (`fcl1_imperator_artifacts_*`)**: 27 save-verified Imperator: Rome treasures + 8 bespoke FCL1 Campaign Relics (35 artifacts total).
- **Great Wonders (`fcl1_imperator_wonders_*`)**: Reserved namespace for Handover 06.

## Dependencies
- `FCL1 core export`
- `FCL1 Bloodlines`

## Installation
After merging, copy `FCL1_imperator-legacy.mod` into:
```
%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\
```
and enable **FCL1 Imperator Legacy** in your Paradox Launcher playset after `FCL1 core export` and `FCL1 Bloodlines`.

## Mid-Campaign Save Compatibility
The artifact spawner hooks into both `on_game_start_after_lobby` and `yearly_global_pulse`, guarded by the persistent global variable `fcl1_imperator_artifacts_spawned`. On an existing save, relics spawn once on the next January 1 yearly pulse and never duplicate on reload.

Recipient priority per Imperator dynasty (`dynn_irtock3_*`):
1. Living human player of the dynasty (including landless adventurers)
2. Living landed dynasty head (excluding `house_vaisali_kasake` for Scythia)
3. Highest-tier living landed dynasty member (excluding `house_vaisali_kasake` for Scythia)
4. Current holder of the ancestral kingdom (`k_*`)
5. Current holder of the ancestral capital county (`c_*`)

## Source Data Notes
Real treasure ownership was extracted directly from the binary `gamestate` of `FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome` (country reliquary blocks and province holy-site treasure slots). Numidia (`cid=271`, `MAU`/`NUM`) held `0` treasures in that final save, so its two heirlooms are bespoke campaign relics grounded in `game-1-imperator-rome/EVENTS.md`.

All artifacts are created with `decaying = no` and unrestricted templates so every surviving or converted dynasty benefits equally regardless of current faith or culture.
