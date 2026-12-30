# FCL1_eu4-bridge changes

## v1.0.0

### Added
- Add standalone `FCL1_eu4-bridge` submod implementing the **Dusk of Feudalism** Situation (`fcl1_dusk_of_feudalism`, `1380`–`1444`), triggering automatically via `yearly_global_pulse` (and `on_game_start_after_lobby` if starting in `1380+`) for full mid-campaign save compatibility.
- Add **Phase 1 — Centralization & Consolidation (`1380`–`1420`)** granting `+15%` development growth and `-15%` building construction time to landed rulers, and unlocking the **Late-Game Border Consolidation** decision (`fcl1_late_game_border_consolidation_decision`) for independent human rulers (`5`-year cooldown) to release eligible non-de-jure AI direct vassals capped at `tier_kingdom` (never creating 1-county Emperors; excludes vassals at war, recently released within `10` years, holding human sub-vassals, Heads of Faith, Holy Orders, Mercenaries, or non-vassalizable governments) in exchange for scaled Prestige, capital development progress (capped at `+200` per use), and a 10-year mutual truce.
- Add **Phase 2 — Eve of the Modern World (`1420`–`1444`)** with a global narrative event (`fcl1_eu4_bridge.0001`), the gentle **Imperial Overextension** Situation modifier (`-10` vassal opinion, `-10%` domain tax, `-10%` vassal tax) applied directly via the `overextended_realms` participant group for independent realms with `realm_size >= 250` (cleared immediately upon dropping below `250`), and three one-time gold-sink decisions (scoped so human vassals never lock out their human liege):
  - **Charter the Grand Treasury** (`2,500` gold -> `+2` capital development, `+350` prestige, permanent `fcl1_grand_treasury_modifier`).
  - **Found the Royal Academy** (`3,500` gold -> `+3` capital development, `+500` prestige, permanent `fcl1_royal_academy_modifier`, 25-year `fcl1_royal_academy_patron_modifier`).
  - **Commission the Naval Arsenals** (`4,000` gold -> `+3` development in capital or premier coastal realm county, `+600` prestige, permanent `fcl1_naval_arsenals_modifier`, 25-year `fcl1_naval_arsenals_patron_modifier`).
- Add the **1443.1.1 Pre-Export Health Check** event (`fcl1_eu4_bridge.0002`) reminding all human players of Rule 2.18 (landed status, valid primary title, and clean borders) ahead of the `1444` EU4 conversion.
- Add full CK3 1.19 English localization (`localization/english/fcl1_eu4_bridge_l_english.yml`) with UTF-8 BOM encoding.
