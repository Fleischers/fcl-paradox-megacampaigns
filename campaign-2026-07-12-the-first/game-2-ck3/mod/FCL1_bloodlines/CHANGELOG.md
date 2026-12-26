# FCL1_bloodlines changes

## [Unreleased]

### Changed
- Rebalance `blood_of_muhammad` (`direct_vassal_opinion`: `30` -> `10`) and `blood_of_muhammad_secondary` (`different_culture_opinion`: `50` -> `10`, `different_faith_opinion`: `50` -> `10`) to reduce permanent Caliphate opinion stacking and close the marriage inheritance exploit.
- Restrict `blood_of_muhammad` and `blood_of_muhammad_secondary` birth inheritance via `on_birth_child` (`common/on_action/fcl1_bloodlines_birth.txt`) so only AI members of the Abbasid dynasty (`house_fcl1_abbasid`'s dynasty) can inherit them, and hide both traits from Ruler Designer (`shown_in_ruler_designer = no`); existing living holders in ongoing saves are untouched.
- Keep `blood_of_muhammad_development_modifier` `development_growth_factor = 10.0` (`+1000%`) and add flat `development_growth = 1.0` (`+1.0`/month), updating its localization descriptions accordingly.

## v1.2.0

### Changed
- Lower primary bloodline single-parent inheritance chance (`inherit_chance`) from `90%` to `80%` across all 11 regional primary bloodline traits and `blood_of_muhammad` (two-parent inheritance remains `100%`, `blood_of_the_winner` remains `70%`, and `*_secondary` traits remain `60%`).

## v1.1.0

- Exclude `Vaisali-Kasake` (`house_vaisali_kasake`) from receiving `blood_of_scythia` at game start while keeping `blood_of_scythia_secondary` ("Spirit of the Steppe")
- Buff Muhammad bloodline: `direct_vassal_opinion = 30`
- Add custom `256x256` trait icons (`B8G8R8A8_UNORM` `.dds` and `.png` previews) and wire `icon = <trait_id>.dds` for all 11 regional `*_secondary` bloodline traits
- Fix CK3 1.19 trait syntax/modifiers in `00_bloodlines.txt` and convert all primary bloodline `.dds` trait icons to uncompressed `B8G8R8A8_UNORM`

## v1.0.6

- Initial mod upload to Steam Workshop