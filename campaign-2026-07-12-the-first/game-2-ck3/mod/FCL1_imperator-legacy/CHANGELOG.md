# Changelog

All notable changes to **FCL1 Imperator Legacy** are documented here.

## v1.0.0

### Added
- Imported **50** completed Imperator: Rome Great Wonders (30 player-built monuments from Albion, Dacia, Scythia, Greater Iberia/Tartessia, and Tuscia — including Dacia's *Tomb of Sveshtari* from `EVENTS.md` and Albion's *Big Powerful Ben* — plus 20 surviving non-vanilla historical wonders) as balanced CK3 1.19 special buildings (`common/buildings/fcl1_imperator_wonders_buildings.txt`).
- Added an upgradeable restoration tier for Dacia's *Tomb of Sveshtari* (`fcl1_gw_tomb_of_sveshtari` → `fcl1_gw_tomb_of_sveshtari_02`, 600 gold).
- Implemented mid-campaign save-compatible placement via `fcl1_place_imperator_wonders_effect`, hooked into both `on_game_start_after_lobby` and `yearly_global_pulse` with global guard `fcl1_imperator_wonders_placed` and per-province `has_special_building_slot = no` protection so existing special buildings and Holy Site Grand Temple slots are never overwritten.
- Added flavor notification event `fcl1_imperator_wonders.0001` and English localization (`localization/english/fcl1_imperator_wonders_l_english.yml`, UTF-8 BOM) for human players holding newly recognized ancient wonders.
