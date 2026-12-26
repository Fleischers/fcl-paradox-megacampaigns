# FCL1_steppe-storm changes

## v1.0.0

### Added
- Add **The Steppe Storm: Return of Qalai Scythia (1200–1300)** standalone submod introducing the `fcl1_steppe_storm` Situation centered on `e_IR_Qalai` (`house_vaisali_kasake`, cadet house of Scythia's `dynn_irtock3_2596`).
- Add yearly global pulse trigger starting `1200.1.1` (15% annual roll, guaranteed by `1210.1.1`, guarded by `global_var:fcl1_steppe_storm_started`, mid-campaign save compatible) that elevates an AI `e_IR_Qalai` holder as the Great Khan (`blood_of_scythia`, `fcl1_great_khan_of_qalai`, Conqueror story cycle if game rules permit, war chest, and a non-inheritable ~30k horse-archer host) or revives a `house_vaisali_kasake` warlord on an AI eastern steppe frontier county (`k_dzungaria` / `k_oghuz_il` / `k_caspian_steppe`) without usurping a human player's `e_IR_Qalai` (using titular fallback `e_fcl1_qalai_horde` when `e_IR_Qalai` is player-held).
- Add 3 Situation phases: **Gathering of the Clans** (`situation_fcl1_steppe_storm_gathering`), **The Scythian Tide** (`situation_fcl1_steppe_storm_tide`), and **Fragmentation of the Horde** (`situation_fcl1_steppe_storm_fragmentation`, triggered from `1270.1.1`, 3 Khan deaths, or accelerated by slaying / decisively defeating the Great Khan), concluding by `1300.1.1`.
- Add custom kingdom-tier Steppe Conquest CB (`fcl1_qalai_steppe_conquest_cb`, `group = invasion`) targeting contiguous westward realms (`e_IR_Scythia`, `k_pontic_steppe`, `k_caspian_steppe`, `e_persia`, `k_dacia`, `e_rus`, `e_carpathia`) with strict Rule 2.15–2.16 anti-unland safeguards protecting human players' capital/last counties.
- Add player counterplay decisions: **Fortify the Eastern Marches** (`fcl1_fortify_eastern_marches_decision`), **Submit to the Great Khan** (`fcl1_submit_to_qalai_decision`), and **Form the Anti-Steppe Bulwark** (`fcl1_form_anti_steppe_bulwark_decision`).
- Add `on_death` and `on_combat_end_winner` hooks to track Great Khan deaths and decisive human battlefield defeats, accelerating Fragmentation.
- Add warning and milestone events (`fcl1_steppe_storm.0001`–`0004`) and full CK3 1.19 Situation localization (`localization/english/fcl1_steppe_storm_l_english.yml`).
