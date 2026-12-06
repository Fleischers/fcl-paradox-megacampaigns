# FCL1 Core Export

Base data mod for the FCL1 campaign (Imperator-to-CK3 converted start, 890 bookmark). It is required by the companion submods `FCL1_bloodlines` and `FCL1_rise-of-islam`, which declare it as a dependency so they load after it.

## What it contains

- Converted starting data: titles (`common/landed_titles`, `history/titles`), characters, dynasties and houses, cultures and pillars, religions and holy sites, province history and mappings, wars, struggles, and geographical regions. Many of these paths are listed as `replace_path` in `descriptor.mod`, so the vanilla data is fully replaced.
- Custom cultures with starting innovation history files (`history/cultures/`): `azerbaijani`, `daco_getian`, `ingiloys`, `javakheti`, `zalmoxiani`.
- Custom holy sites for player faiths (`fcl1_*` entries in `common/religion/holy_site_types/all_holy_sites.txt`, localized in `localization/replace/english/fcl1_holy_sites_l_english.yml`), including new Hellenic sites.
- Starting governments: Great Steppe realms such as `e_IR_Qalai`, `k_IR_Dashband`, `k_dzungaria` and related titles start as `nomad_government`, and are exempt from the `irtock3_setup_governments` tribal fallback.
- `Vaisali-Kasake` (`house_vaisali_kasake`) cadet house of Scythia's `Vaisali` dynasty, holding the `Kasake` dynasty members and coat of arms.
- Rebalanced starting barony holdings across the regional province-history files (`history/provinces/k_*.txt`) so counties have a mix of temples, cities and castles and free holding slots.
- Holy-site modifier tweaks, e.g. Rabbinism's Jerusalem site (`IRtoCK3_b_jerusalem_rabbinism`) matches the Vatican.

## Notes

- Targets CK3 `1.19 'Scribe'` (`supported_version="1.19.0.6"`).
- Keep `descriptor.mod` `version` equal to the newest `CHANGELOG.md` heading; see `.claude/skills/mod-changelog-and-versioning.md`.
- Files must stay UTF-8 with BOM (see `.claude/skills/ck3-localization-encoding.md`).
