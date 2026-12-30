# Changelog

## v1.0.0

### Added
- Imported **27 save-verified Imperator: Rome treasures** extracted directly from `FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome` (country reliquaries and owned holy-site slots) across 10 former player realms: Tuscia, Greater Iberia, Dacia, Macedonia, Scythia, Belgia, Greater Armenia, Albion, Germania/Scandia, and Israel.
- Added **8 bespoke FCL1 Campaign Relics** grounded in `game-1-imperator-rome/EVENTS.md`: *Crown of the Italic Victor*, *Albion–Israel Covenant of Eternal Friendship* (twin equippable trinket scrolls for Albion and Israel, usable even by landless adventurers), *Spoils of Carthage* (twin trophies for Greater Iberia and Numidia), *Seal of the Canaanite Rite*, *Argead Diadem*, and *Sveshtari Burial Gold*.
- Added balanced character-scoped artifact modifiers (`common/modifiers/fcl1_imperator_artifacts_modifiers.txt`) aligned with vanilla CK3 1.19 `masterwork` / `famed` / `illustrious` scales, with verified CK3 1.19 `(type, visuals)` pairs across all 35 artifacts.
- Added mid-campaign save-compatible spawner (`common/on_action/fcl1_imperator_artifacts_on_actions.txt`, `common/scripted_effects/fcl1_imperator_artifacts_effects.txt`) hooked into both `on_game_start_after_lobby` and `yearly_global_pulse`, guarded by persistent global variable `fcl1_imperator_artifacts_spawned`.
- Dynamic recipient resolution prioritizes living human players (including landless adventurers) of each `dynn_irtock3_*` dynasty, then landed dynasty heads, highest-tier landed dynasty members, ancestral kingdom holders, and finally ancestral capital county holders.
- Added flavor notification event (`fcl1_imperator_artifacts.0001`) alerting human players when ancient relics are cataloged in their treasury.
- Added full English localization (`localization/english/fcl1_imperator_artifacts_l_english.yml`).

### Notes
- **Numidia (`MAU` / `NUM`, `cid=271`)** held `0` treasures in holy sites or its country reliquary in the final Imperator save (`FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome`), so Numidia receives 2 bespoke FCL1 Campaign Relics grounded in `EVENTS.md` instead of fabricated save treasures.
- All files in this feature are prefixed `fcl1_imperator_artifacts_*` to share `FCL1_imperator-legacy` cleanly with Great Wonders (`fcl1_imperator_wonders_*`).
