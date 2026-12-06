# FCL1_core-export changes

## v1.2.1

### Changed
- Updated `IRtoCK3_b_jerusalem_rabbinism` (Rabbinism's Jerusalem holy site) modifier to match the Vatican (`rome`: `development_growth_factor = 0.1`, `stewardship = 1`) instead of `-30 county_opinion_add` and `-5 different_culture_opinion`.

## v1.2.0

### Added
- Added starting innovation history files (`history/cultures/`) for custom cultures `azerbaijani`, `daco_getian`, `ingiloys`, `javakheti`, and `zalmoxiani`.

### Changed
- Rebalanced `333` starting barony holdings across `34` regional province-history files (`history/provinces/k_*.txt`): cleared `222` overbuilt converter secondary baronies to `none` (`114` cities, `83` castles, `25` temples) to free empty holding slots, and converted `111` secondary baronies to diversify county temple/city/castle mixes (`72` to `church_holding`, `31` to `city_holding`, `8` to `castle_holding`).

## v1.1.0

### Added
- Created `Vaisali-Kasake` (`house_vaisali_kasake`) as a cadet house of Scythia's `Vaisali` dynasty (`dynn_irtock3_2596`), preserving the `Kasake` coat of arms (`e_IR_Qalai`)
- added new holy sites for Hellenics

### Changed
- Moved all 84 members of the `Kasake` dynasty (`dynn_irtock3_16779014`, rulers of `Qalai Scythia` / `e_IR_Qalai`) into the `Vaisali-Kasake` cadet house
- Relocated 15 holy sites across 5 player faiths (`briton_paganism`, `dacian_pagan`, `iberian_pagan`, `rabbinism`, `canaanite_pagan`) to dedicated `fcl1_*` entries in `common/religion/holy_site_types/all_holy_sites.txt` with localization in `localization/replace/english/fcl1_holy_sites_l_english.yml`
- Relocated 4 Heptadic (`scythian_pagan`) holy sites to `b_kakovka` (`c_oleshye`), `b_sarysyn` (`c_sarysyn`), `b_panjikand` (`c_zarafshan`), and `b_aksu_mongolia` (`c_aksu`)
- Changed `Qalai Scythia` (`e_IR_Qalai`) and its 6 direct kingdom vassals (`k_bengal`, `k_himalaya`, `k_kabulistan`, `k_maryul`, `k_oghuz_il`, `k_punjab`) to `nomad_government` at 890.1.1
- Changed `Dashband` (`k_IR_Dashband`) to `nomad_government` at 890.1.1
- Changed `Qocho` (`k_dzungaria`) and its 5 direct vassals (`d_karashar`, `d_gurbantunggut`, `d_charkliq`, `c_burgasutai`, `c_chamil`), `Sakia` (`k_IR_Sakia`) and its direct vassal (`d_IR_North_Tarim_Basin`), `Aktobe` (`k_IR_Aktobe`), `Qalmaqqyrgan` (`k_IR_Qalmaqqyrgan`), `Nakhshab` (`k_IR_Nakhshab`), and `Zhetysu` (`d_zhetysu`) to `nomad_government` at 890.1.1 (`e_kirghiz_khanate` was already `nomad_government`)
- Exempted the converted nomadic realms (`e_IR_Qalai`, `k_IR_Dashband`, `k_dzungaria`, `k_IR_Sakia`, `k_IR_Aktobe`, `k_IR_Qalmaqqyrgan`, `k_IR_Nakhshab`, `d_zhetysu`) from the `irtock3_setup_governments` Great Steppe tribal fallback so they remain `nomad_government` at game start

## v1.0.6

- Initial mod upload to Steam Workshop