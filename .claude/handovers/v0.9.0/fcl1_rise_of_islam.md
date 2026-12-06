# FCL1 Rise of Islam Handover

Updated: 2026-12-03

## Project

`FCL1_rise-of-islam` is a companion CK3 submod for `FCL1_export` and optional `FCL1_bloodlines`, located at `game-2-ck3/mod/FCL1_rise-of-islam`. It is intended to load after its dependencies. The main implementation notes and broad in-game checklist are in that mod's `README.md`.

## Work completed

- Added the Islamic Caliphate Hegemony, its de jure empire links, and the Abbasid Ash'ari starting ruler in Najd. Hegemony title creation requires a faith in the Islamic religion. The startup effect gives him 25,000 gold (5,000 existing plus 20,000 added), level-5 Legitimacy, 10,000 prestige, 1,000 piety, and 50,000 event troops in three armies (20,000 + 20,000 + 10,000), all under one-time flags. Blood of Muhammad gives +20 direct vassal opinion.
- Added the Mecca capital relocation hook and ensured the Abbasid house/Blood of Muhammad setup via the Bloodlines integration.
- Added 900, 950, and 1100 invasion waves with dynamic target eligibility and yearly retry behavior. The 950 wave creates an Ash'ari adventurer-general. Player pagan defenders can choose Catholicism or Orthodoxy for a war-bound defense army.
- Added regional Ash'ari county/ruler conversion scheduling, region-specific player notifications, and FCL1 bloodline exclusions.
- Added the submit-to-Caliphate option, Ashkenazi Escape, and Flee to Germania. The player submission decision is available only when the ruler borders a county under the Caliphate or is at war with its holder. Flee relocation supports eligible Germanian and independent duchies, title payouts, minimum obligations, Feudal government, and Legitimacy preservation. Its target pool is limited to Bohemia, Germania Superior, Belgia, Frisia, Saxony, Denmark, and Central Germania; it samples at most one random eligible duchy from each kingdom and searches for counties only if no duchy candidate exists. Sweden, Norway, Vistulia, and Lithuania are excluded. The old `kingdom = title:...` title-trigger comparisons were removed because the game log reports them as invalid; allowlist membership is enforced by traversing only the explicit kingdom title scopes. Flee is available only through 1000. Unheld de jure duchies inside the seven allowlisted kingdom hierarchies are eligible if the duchy has landed counties and no player or FCL1 Blood-trait titleholder would be displaced. The county fallback excludes bloodline-trait holders of the selected county and underlying duchy. After either destination is granted, every county in the destination duchy is converted to Catholicism. Tribal holdings in acquired counties are converted to castle holdings with replacement buildings generated from their prior building level. When the fallback is used, Flee grants an additional 1,000 gold. The AI decision is backed by a monthly enforcement effect: every landed, independent AI Ash'ari ruler is vassalized to the living Caliphate holder through 1000, with minimum feudal obligations for feudal rulers.
- Fixed Abdallah's early-war kickoff: it called an undefined `can_use_conquest_cbs_trigger`, passed the CB as `casus_belli` to `start_war` (the supported effect argument is `cb`), and used invalid `kingdom/empire = title:...` checks. Candidates now pass `can_declare_war` for the specific county-conquest CB, and monthly retries continue from 891 through 905 until war starts while retaining protected-realm, Ash'ari, and human-realm exclusions.
- Modified script/localization files use UTF-8 with BOM; recent static checks found balanced braces and no trailing whitespace.
- Current FCL1 bloodline inheritance chances after two separate +5 percentage-point increases: the 11 regional primary traits and Blood of Muhammad are 90%; Blood of the Winner is 70%; all 11 secondary traits are 60%. Both-parent inheritance values were left unchanged (100% for primary/winner/Muhammad, 90% for secondary traits).

## Latest change set and current final state

The recent escape and AI requests are implemented on the current branch:

- Flee to Germania now admits occupied or unheld de jure duchies in the seven approved kingdoms only when its target hierarchy has no human or FCL1 Blood-trait owner to displace. Direct human-held target titles and titles tied to another human player's dynasty stay excluded. This addresses the reported case where a bloodline character was replaced.
- If no eligible duchy can be selected, the decision uses an eligible county and its underlying de jure duchy, adds 1,000 gold, moves the capital, and makes every county in the destination duchy Catholic. The decision expires after 1000. It keeps direct/vassal payout rates, Feudal government, Legitimacy, and minimum-obligation vassalization under Germania.
- Ashkenazi Escape now transfers the former realm's old titles after the new destination has been granted and the player has been relocated and vassalized. The recipient is the living Caliphate holder, or a new 20-year-old Abbasid if there is no living holder. The former realm's counties adopt the recipient's culture and faith; counties in the new destination duchy instead adopt the player's culture and faith. The new Germania holdings are excluded from the old-title transfer.
- Independent landed AI Ash'ari rulers are submitted to the living Caliphate holder during game setup and then by a monthly enforcement effect through 1000, in addition to the AI decision. Feudal vassals receive minimum tax and levy obligations.
- The earlier spread investigation resulted in a one-time 900 burst guarded against reload repeats, with county spread allowed under human top lieges while human characters and bloodline characters stay protected from forced character conversion. The 950 and 1100 regional queues remain gradual.

These are the intended script outcomes, not runtime-confirmed results. The Ashkenazi transfer and Flee eligibility/fallback still need in-game verification on a copied save. The 900 burst also needs a fresh 890-start check and a save/reload check against duplicate execution. Script parse and runtime behavior have not been validated in CK3 during this change set.

## Latest in-game observations: unresolved AI behavior

- The first-15-year Abbasid inactivity is addressed in script, but still needs a clean 890 runtime verification after the kickoff corrections.
- Independent AI Ash'ari submission is now also invoked from game setup, immediately after the Caliphate holder and titles are initialized, then retried each monthly pulse through 1000.12.31. The old note that rulers were not submitting remains unverified against a clean run after this change.
- The on-action wiring, scopes, and effect arguments have now been checked statically. Runtime verification remains outstanding: from a fresh 890 start, confirm the kickoff actually starts a legal war by 905 when an eligible neighbor exists, and confirm independent landed AI Ash'ari rulers become Caliphate vassals during setup or the first monthly retry. Check CK3 `error.log` for unknown triggers/effects, invalid CB arguments, or failed title changes, and `game.log` for the selected defender/target and resulting liege changes.

## Rise of Islam Situation prototype

- Added `common/situation/situations/fcl1_rise_of_islam_situation.txt`, using the export's `common/situation/situations/` folder convention. It defines one display-only `ashari_spread` sub-region and two observer groups: landed Ash'ari rulers and other landed rulers. The groups have no modifiers, callbacks, conversion effects, or player/top-liege filters, so human-held counties remain in the map region and character immunity behavior remains owned by the existing scripted spread effects.
- The sub-region is built from the same title scopes passed to the Ash'ari spread effects: `e_germany`, `k_africa`, `e_maghreb`, `k_illiria`, `e_mali`, `k_central_italy`, `e_rus`, `e_scandinavia`, `e_kanem_bornu`, `e_armenia`, `e_spain`, and `k_dacia`. `k_africa` is the mod's Numidia spread key; `k_central_italy` is the populated county scope used for Tuscia. No new geographical-region key is required.
- The Situation starts at or after 890.1.1 from game setup, with the monthly pulse as an idempotent fallback for existing saves. Its four descriptive phases are buildup, 900 burst, 950 expansion, and 1100 consolidation. Phase updates read `fcl1_ashari_spread_900_burst_complete` and dates only; they do not replace or trigger the existing conversion queues.
- UI keys are `window = situation`, `gui_window_name = "window_situation"`, and `map_mode = sub_regions`. `window` is an enum selecting the GUI code API, not the situation type key; setting it to `fcl1_rise_of_islam` was invalid and prevented the list entry from opening the detail window. The base game defaults to the same `window_situation` GUI, so no bespoke `.gui` widget is needed. The Sunni icon and title, description, and phase localization keys are present. Confirm in-game that the generic window opens and displays the phase and mapped title hierarchies.
- Files to verify in-game: the Situation definition, `fcl1_ensure_rise_of_islam_situation_effect`, `fcl1_update_rise_of_islam_situation_phase_effect`, the calls in setup/monthly/yearly on-actions, and the added localization keys in `fcl1_rise_of_islam_l_english.yml`. Check start at 890, phase transition after the one-time burst, phase change at 950.1.10 and 1100.1.10, and no replay of the 900 burst.

## Caliphate Mecca seizure decision

A player/AI decision was added so the Caliphate ruler can revoke `c_mecca` from a holder in the Caliphate realm and set it as the realm capital. The AI weight is intentionally high so it takes the decision when eligible. Verify that it becomes available when Mecca is directly held by the Caliph or by a realm vassal, transfers the county cleanly, and moves the capital; it should not appear when Mecca is outside the realm or is already the capital.

## Ash'ari spread: current behavior and issue to verify

The 900 spread burst is in `common/scripted_effects/fcl1_rise_of_islam_effects.txt`, in `fcl1_process_ashari_900_burst_effect`, called by the yearly pulse. The 950 and 1100 queues remain in `fcl1_process_monthly_ashari_spread_effect`.

- **900 burst:** runs on the first yearly pulse that sees `current_date >= 900.1.1`. A persistent `fcl1_ashari_spread_900_burst_complete` global variable is set before conversion, then Germania (50%), Numidia (65%), Maghreb (55%), Illyria (50%), Mali (50%), and Tuscia (one eligible county plus two separate 50% attempts) run in the same pulse. Legacy saves already marked complete, or loaded after 901 with the 900 invasion flag, are marked migrated instead of receiving a late duplicate burst.
- **950 batch:** Rus (33%), Scandinavia (33%), Kanem Bornu (33%), Greater Armenia (10%), Iberia (10%), Dacia (10%), one region per pulse after 950.1.10.
- **1100 batch:** Mali, Kanem Bornu, and Maghreb at 5% each, one region per pulse after 1100.1.10.
- These are per-county random chances, not percentages of population. Any non-Ash'ari county with a holder can have its county faith changed, including counties under human top lieges and counties held by Blood-trait characters. The county holder's character faith changes only if the holder is AI and lacks every trait checked by `fcl1_has_bloodline_trait_trigger` (including `blood_of_muhammad`). Tuscia's helper changes county faith only.
- The yearly invasion is separate from the spread burst and later monthly queues. It needs an eligible pagan AI target; winning its invasion CB changes the faith of one random county in the target title's de jure hierarchy. It is not a mass-conversion wave.
- **Legacy migration:** the one-shot burst effect marks the 900 burst complete without converting if the old 900 queue was already complete, or if the save is at/after 901.1.1 and the 900 invasion global is already set. Otherwise, the 900 burst runs once on the first yearly pulse at/after 900.1.1. The persistent burst flag is set before conversions to prevent replay after reload.
- **Notification mismatch to check:** the spread effect calls the notification effect regardless of whether any county actually converted. The README says regions without conversions do not receive events, but the current effects do not appear to gate notifications on a successful conversion.

The current user reported waiting until 910 and seeing little Ash'ari spread. No runtime test has established which case applies. If the submod was active before 900, the full 900 burst should have run at the first yearly pulse in 900, though independent county rolls can still produce sparse results. If the mod was enabled/updated after 901 and the invasion flag is already present, the migration guard may explain the absence of catch-up.

## Next actions

1. **Check the spread in-game first.** On a copy of an 890 start with the mod active, inspect county faiths after the first yearly pulse at/after 900.1.1. Record changes across Germania, Numidia, Maghreb, Illyria, Mali, and Tuscia, distinguish county faith changes from ruler faith changes, then save/reload and confirm the burst flag prevents a replay.
2. For a late-loaded save, check `fcl1_ashari_spread_900_burst_complete`, `fcl1_rise_of_islam_wave_900`, and `fcl1_ashari_spread_900_complete` to confirm the legacy migration path. Review CK3 `error.log` and `game.log` for script parse/unknown-scope errors.
3. The current legacy migration intentionally avoids applying the new burst on saves where the old 900 queue already completed or the save has passed 901 with the 900 invasion already flagged.
4. Verify in-game that county faith can change under human top lieges and on counties held by Blood-trait characters, while human-controlled characters and Blood-trait characters keep their own faith. The current human notification fires once per region even if no conversion roll succeeds.
5. Continue runtime checks for the 950 and 1100 batches, invasion target eligibility, and the player relocation decisions. Do not treat static brace/BOM checks as in-game validation.
6. From a clean 890 start, confirm the Abbasid monthly kickoff launches a legal county-conquest war by 905 when at least one eligible neighboring AI target exists; confirm protected, Ash'ari, and human-led realms are not selected. Check `error.log` for unknown trigger/effect arguments and `game.log` for the declared CB, defender, and target county.
7. Reproduce independent AI Ash'ari rulers failing to submit immediately; confirm the monthly enforcement pulse reaches them, verify the live Caliphate holder scope, and inspect title/vassal change resolution and AI decision timing.

## Related file

`FCL1_bloodlines/common/dynasties/00_abbasid_dynasty.txt` only assigns the Abbasid dynasty name and Adnanite culture; it does not itself control Ash'ari spread.

## Mecca title and capital behavior

- Diagnosis: the capital mover only called `set_realm_capital` when the Caliph directly held `c_mecca`. The title-gain hook ran in the gaining holder's scope, so it could not move Mecca up from a vassal-of-vassal. The Caliph's existing decision could revoke Mecca from within the realm and relocate the capital, but AI decision timing was not guaranteed.
- The Mecca decision now delegates to `fcl1_caliphate_secure_mecca_effect`. A yearly pulse invokes the same effect for the Islamic Caliphate holder when Mecca is held anywhere in the Caliph's realm and the capital is elsewhere. The effect revokes `c_mecca` to the Caliph, then makes it the realm capital. The explicit Mecca decision remains available for a player Caliph.
- Static review completed; a clean in-game run is still needed to confirm title revocation from a nested vassal succeeds and the capital changes. Check `error.log` and `game.log` for title-change or scope errors.
## Rise of Islam Situation display update

- Added explicit 600-year maximum durations to all four phases so the Situation UI has a valid end date; the existing monthly/yearly date and burst-flag script still controls phase transitions. The maximum duration is beyond the campaign end and should not cause the conversion queues to fire or advance early.
- Added phase icons and small county-opinion/monthly-piety modifiers so Phase Effects is populated. Updated the phase and participant-group descriptions. Participant membership remains descriptive; spread may affect counties under human top lieges, while human characters and FCL1 Bloodline holders remain protected from forced conversion.
- No spread effects, dates, flags, or queue hooks were changed. Static checks completed; verify end dates, phase effects and icons in the Situation window, phase transitions at 900/950/1100, and `error.log` for parser or unknown-modifier errors in a fresh 890 campaign.

## 900 Ash'ari burst: Sicily and Sardinia

- Added `k_sicily` and `k_sardinia` to the one-time 900 burst using the existing county spread effect at 100% chance. This converts every non-Ash'ari county under those de jure kingdoms while preserving the existing protected-character and bloodline safeguards.
- Added both kingdoms to the Situation's mapped Ash'ari spread sub-region and updated the 900 phase description. The existing global one-time burst guard remains the only trigger; no additional queue or repeat behavior was introduced.
- The same 900 burst now also fully converts the de jure counties of `d_granada` and `d_sevilla` (workspace title keys; Seville is spelled `sevilla` in the key). Both duchies are included in the Situation map region.

## Immediate Mecca acquisition for the Caliph

- The prior monthly fallback required an AI Caliph and only checked after the realm already contained Mecca. It has been moved to the yearly pulse. An immediate `on_vassal_change` hook that detects when `c_mecca` is now under the Islamic Caliphate holder, including a nested vassal realm, and invokes the existing revoke-and-capitalize effect.
- The title-gain hook now sends Mecca to the Caliph if the county is acquired while already inside the realm. Game setup also checks whether Mecca is already within the realm. The title is transferred directly to the living Islamic Caliphate holder and `set_realm_capital` runs after the transfer.
- Needs in-game verification: acquire Mecca by vassalizing its liege while its holder is a vassal-of-vassal, then confirm `c_mecca` is directly held by the Caliph and the capital changes on the same day. Check `error.log` for invalid on-action scopes or title-change errors.

## Sicily coverage correction for the 900 burst

- The first Sicily target used `k_sicily`, but in `FCL1_export` that title is empty and the actual Sicilian counties are under `d_sicily` (de jure `k_magna_graecia`). Since the spread helper walks a title's de jure hierarchy, that empty title converted no counties.
- Changed the 900 burst and Situation sub-region to target `d_sicily` at 100% chance. This covers its Sicilian counties and continues to use the existing protected character conversion checks.
- Runtime confirmation still needed in a fresh 890 start: check the Sicilian counties after the 900 burst and verify the burst completion flag is set.

## Situation cohesion and AI dismantling war

- Ash'ari participant rulers receive phase-specific vassal opinion and piety bonuses: +15 / +0.05 monthly piety in buildup, +10 / +0.2 during the 900 wave, +5 / +0.1 during 950 expansion, then no character bonus in 1100 consolidation.
- Added an AI-only late-phase decision for independent non-Ash'ari Situation participants with kingdom rank or higher and at least 100 realm counties. It starts a dedicated war against the Caliphate title. On attacker victory, the Caliph's direct vassals become independent and `h_islamic_caliphate` is destroyed. The CB is scripted-only and cannot be declared by player characters.
- Static review only; verify that an eligible AI ruler starts the war in the final phase, no player receives the decision, and victory releases vassals and removes the Hegemony title. Review `error.log` for CB validation, title scope, and `becomes_independent` errors.
