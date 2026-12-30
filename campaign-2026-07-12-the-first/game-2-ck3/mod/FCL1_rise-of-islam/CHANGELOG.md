# FCL1_rise-of-islam changes

## [Unreleased]

### Added
- Add one-time save-compatible player decision `Petition the Caliph for Protected Status` (`fcl1_petition_caliph_protected_status_decision`) for already-submitted direct feudal human vassals of `h_islamic_caliphate` (such as Israel and Albion in Session 1) whose contract does not yet protect both `religious_rights` and `title_revocation_rights`, retroactively setting both to `level = 1`.
- Add `Seek Christian Sanctuary` (`fcl1_seek_christian_sanctuary_defense_decision`) for non-vassal pagan human players who are primary defender in an external war against `h_islamic_caliphate.holder`, wiring the previously unreachable `fcl1_islam.0001` conversion-for-defense-troops event to an explicit once-per-lifetime defensive decision.

### Changed
- Grant protected `religious_rights` and `title_revocation_rights` (`level = 1`) alongside minimum tax/levy obligations in `fcl1_submit_to_islamic_caliphate_decision` when the submitting ruler is feudal.
- Reconcile `fcl1_ashkenazi_escape_decision` and `fcl1_flee_to_germania_decision` to share one live `script_value` payout (`fcl1_escape_gold_payout_value` in `common/script_values/fcl1_rise_of_islam_values.txt`): `1,000` flat gold plus `10%` title compensation (`5`/barony, `20`/county, `75`/duchy, `150`/kingdom, `300`/empire direct; one-fifth for vassal/sub-vassal titles), capped at `3,000` total gold. Sync `README.md` with actual payouts and the `890`–`1050` timeline (replacing outdated `1100` references).

### Fixed
- Fix `fcl1_decolonize_decision` so released vassals are elevated by at most 1 tier above their current tier and capped at `tier_kingdom` (no more 1-county titular Emperors), scale starter gold via `fcl1_decolonize_starter_gold_value` to `100` per sub-realm county clamped to `[200, 1000]`, guard `clear_saved_scope = new_title` with `exists = scope:new_title`, and replace the `current_date <= 900.12.31` cap with a 10-year cooldown (`cooldown = { years = 10 }`).
- Guard `fcl1_islam.0001` and its `fcl1_islamic_invasion_cb` `on_declaration` hook with `fcl1_christian_sanctuary_defense_used` so it cannot double-fire, exclude internal Caliphate civil wars (`using_civil_war_cb_trigger = no` and `NOT = { is_vassal_or_below_of = title:h_islamic_caliphate.holder }`), and update `fcl1_islam.0001` to bind spawned troops to any external defensive war against `h_islamic_caliphate.holder` with `exists = scope:fcl1_defense_war` and `exists = capital_province` safety guards.

## v2.0.1

### Fixed
- Fix invalid `title:$TITULAR_KINGDOM$ = title:...` trigger comparisons in `fcl1_execute_explayer_return_for_nation_effect` (`common/scripted_effects/fcl1_explayer_returns_effects.txt`) that left `limit` blocks empty and caused non-Kavaland returning dynasties to receive `faith:rabbinism` (instead of their target duchy's local faith) and non-Etruria returning claimants to receive `blood_of_the_winner`.

## v2.0.0

### Added
- Add **Ex-Player Dynasty Return Invasions** for all 11 Imperator-era bloodline dynasties (`Turdetania`, `Getia`, `Roxolania`, `Cromenia`, `Icenia`, `Scandia`, `Etruria`, `Macedonia`, `Kavaland`, `Numidia`, and `Remia`): whenever an unplayed dynasty has zero landed living members for 2 consecutive yearly pulses (ignoring `house_vaisali_kasake` in India for Roxolania), a bloodline claimant (or revived 22-year-old scion with a fertile spouse) rallies a temporary landless host and launches `fcl1_explayer_return_duchy_cb` for a single duchy in its ancestral homeland or neighboring backup kingdoms, notifying all players via `fcl1_explayer_return.0001`.
- Add 11 uncreatable permanent titular kingdoms (`k_fcl1_return_turdetania` through `k_fcl1_return_remia`) using each nation's original Imperator RGB map color and Coat of Arms (`common/landed_titles/fcl1_explayer_returns_titles.txt`, `common/coat_of_arms/coat_of_arms/zzzz_fcl1_explayer_returns_coas.txt`), granted on invasion victory alongside feudalization, a supply-free standing garrison (`6,000` levies plus armored footmen, pikemen, bowmen, and trebuchets), and `500` gold; invasion hosts spawn as two supply-free armies (`2.0x` combined defender + ally strength plus mercenary headroom, `10,000`–`120,000` total levies, heavy Men-at-Arms, trebuchets, `1,500` gold, and 2 commanders), and failed or invalidated return wars apply a 15-year per-dynasty cooldown.
- Protect all counties and duchies held by human players or living human-player dynasties from return targeting and title transfers, exclude `d_latium` for Etruria, keep Kavaland strictly `rabbinism` (targeting Palestine and Rabbinism holy-site duchies first), and prefer pure AI non-Caliphate realms and ancestral county cultures before fallback targets.

### Fixed
- Restore missing UTF-8 BOM (`EF BB BF`) on `common/scripted_triggers/fcl1_rise_of_islam_triggers.txt` to eliminate CK3 lexer BOM warnings.

## v1.3.0

### Added
- Add repeatable player-only `Decolonize` decision (`fcl1_decolonize_decision`, available through `900`, costing `1,000` gold) that elevates every direct vassal outside your held de jure titles to a new titular title of the same tier as your primary title (preserving their Coat of Arms and map color, granting each decolonized ruler `1,000` gold with a 10-year mutual truce, and awarding `25` Prestige per released county plus `+50` per Duke / `+100` per King / `+400` per Emperor).

### Changed
- Lower AI priority for `fcl1_caliphate_vassalize_cb` (Caliphate Subjugation: `ai_score` `100000` -> `50`, and limit Conqueror AI evaluation to a `15%` roll behind `clan_invasion_war` and `major_religious_war` once the war chest is full) so the Caliphate primarily chooses Clan Invasions and standard Conqueror wars.

### Fixed
- Restore missing UTF-8 BOM (`EF BB BF`) on `localization/english/fcl1_rise_of_islam_l_english.yml` and `common/casus_belli_types/fcl1_rise_of_islam_wars.txt` so CK3 loads all Rise of Islam Situation, decision (`Flee to Germania`, `Submit to the Islamic Caliphate`, `Call the Caliph to Our Defense`), CB, and event localization keys.
- Add missing CK3 Situation localization keys (`situation_type_fcl1_rise_of_islam`, `situation_type_fcl1_rise_of_islam_desc`, `fcl1_rise_of_islam_sub_region_ashari_spread`, `fcl1_rise_of_islam_ashari_rulers`, and `fcl1_rise_of_islam_other_rulers` character-modifier breakdown labels) and align phase descriptions with the `890`–`1050` timeline.

## v1.1.0

### Added
- Include Islamic Caliphate Hegemony (`h_islamic_caliphate`) heartland and active realm in the Rise of Islam Situation, applying Ash'ari ruler buffs and `-0.1` monthly prestige plus a `-20%` faith conversion cost bonus to non-Ash'ari participant rulers during active spread phases.
- Add castle holding and Camelry (`camel_farms_01`) in `b_ad-dathina` (`c_subay`) and start `story_conqueror` for the starting Abbasid Caliph after lobby.
- Add Caliph (`h_islamic_caliphate` holder) as a defender (`add_defender`) in ongoing external defensive wars and cancel active wars with the Caliphate inconclusively when submitting via `fcl1_submit_to_islamic_caliphate_decision` or AI Ash'ari submission.
- Add `fcl1_caliphate_vassalize_cb` (Caliphate Subjugation, `group = vassalization`) for the `h_islamic_caliphate` holder against bordering independent kingdom/empire-tier human players (including Conqueror AI evaluation via `ai_start_best_war`), usurping their highest-tier title(s) and vassalizing both them and all their direct vassals under the Caliphate on victory.
- Add `fcl1_call_caliph_to_defensive_war_decision` allowing player vassals of `h_islamic_caliphate` to call the Caliph in as a defender (`add_defender`) once an external border/defensive war has lasted at least 5 years (`1,825` days).

### Changed
- Increase vassal opinion bonuses for Ash'ari rulers and switch starting Abbasid Caliph to `clan_government` (unlocking County/Duchy Conquest and Clan Invasion CBs).
- Move the final Rise of Islam consolidation phase and 3rd spread/invasion wave from `1100` to `1000`, and end the Situation in `1050`.
- Attach independent AI Ash'ari ruler submission directly to the `900` and `950` Rise of Islam Situation phases (`900`–`1000`).
- Require bordering an Islamic ruler (or their vassal) or having an Islamic liege to activate `fcl1_flee_to_germania_decision`.

### Fixed
- Fix `fcl1_flee_to_germania_decision`: capital is now always a county, each held county is surrendered to its own local ruler (higher titles and baronies to one landed ruler), the Germanian emperor is excluded, and destination duchies/fallback counties must be de jure Germania (e.g. Holland) or held in the Germania realm, never a foreign empire's realm; the allowlist drops Denmark (Bohemia, Germania Superior, Belgia, Frisia, Saxony, Central Germania).
- Fix `fcl1_ashkenazi_escape_decision`: invalid `adnanite` culture scope, Abbasid house for the fallback Caliph, zero-county grants, missing feudal/tribal-to-castle conversion, bloodline/human-dynasty/Germania-realm safeguards, an updated kingdom allowlist (Germania Superior, Saxony, Central Germania, Bohemia, Vistulia, Lithuania), and minor baronies being dumped on the Caliph; obligation changes are skipped for independent rulers in both escape decisions.
- Fix `fcl1_rise_islam_ruler_effects_concept` Phase Effects localization, decision pictures/confirmation keys, and `fcl1_islamic_invasion_cb` / `fcl1_dismantle_islamic_hegemony_cb` CB script errors.
- Fix `blood_of_muhammad_development_modifier` (`+1000%` Development Growth) and monthly Caliphate pulse hooks by replacing non-existent `monthly_global_pulse` with `on_game_start_after_lobby`, Situation `on_monthly`, and `quarterly_playable_pulse`.

## v1.0.6

- Initial mod upload to Steam Workshop