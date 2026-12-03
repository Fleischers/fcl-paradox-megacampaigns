# FCL1 Rise of Islam Handover

Updated: 2026-12-02

## Project

`FCL1_rise-of-islam` is a companion CK3 submod for `FCL1_export` and optional `FCL1_bloodlines`, located at `game-2-ck3/mod/FCL1_rise-of-islam`. It is intended to load after its dependencies. The main implementation notes and broad in-game checklist are in that mod's `README.md`.

## Work completed

- Added the Islamic Caliphate Hegemony, its de jure empire links, and the Abbasid Ash'ari starting ruler in Najd. The startup effect grants the starting stats, legitimacy, prestige, event troops, and Ash'ari faith in the capital county.
- Added the Mecca capital relocation hook and ensured the Abbasid house/Blood of Muhammad setup via the Bloodlines integration.
- Added 900, 950, and 1100 invasion waves with dynamic target eligibility and yearly retry behavior. The 950 wave creates an Ash'ari adventurer-general. Player pagan defenders can choose Catholicism or Orthodoxy for a war-bound defense army.
- Added regional Ash'ari county/ruler conversion scheduling, region-specific player notifications, and FCL1 bloodline exclusions.
- Added the submit-to-Caliphate option, Ashkenazi Escape, and Flee to Germania. Flee relocation supports eligible Germanian and independent duchies, title payouts, minimum obligations, Feudal government, and Legitimacy preservation. Its target pool is limited to Bohemia, Germania Superior, Belgia, Frisia, Saxony, Denmark, and Central Germania; it samples at most one random eligible duchy from each kingdom and searches for counties only if no duchy candidate exists. Sweden, Norway, Vistulia, and Lithuania are excluded. The old `kingdom = title:...` title-trigger comparisons were removed because the game log reports them as invalid; allowlist membership is enforced by traversing only the explicit kingdom title scopes. Flee is available only through 1000. Unheld de jure duchies inside the seven allowlisted kingdom hierarchies are eligible if the duchy has landed counties and no player or FCL1 Blood-trait titleholder would be displaced. The county fallback excludes bloodline-trait holders of the selected county and underlying duchy. After either destination is granted, every county in the destination duchy is converted to Catholicism. When the fallback is used, Flee grants an additional 1,000 gold. The AI decision is backed by a monthly enforcement effect: every landed, independent AI Ash'ari ruler is vassalized to the living Caliphate holder through 1000, with minimum feudal obligations for feudal rulers.
- Diagnosed Abdallah's passive AI behavior: the logs did not explain a refusal. He already had `brave` and `ambitious`; a custom Conqueror's Drive trait and a retryable county-conquest kickoff were added. The kickoff checks monthly from 891 through 892 and avoids protected, Ash'ari, and human-led target realms.
- Modified script/localization files use UTF-8 with BOM; recent static checks found balanced braces and no trailing whitespace.
- Raised inheritance for the 12 non-secondary FCL1 bloodlines that were at 70% to 80%, including Blood of Muhammad. Secondary traits remain at 50%; the separately tuned Blood of the Winner remains at 60%. `both_parent_has_trait_inherit_chance` values were not changed.

## Latest change set and current final state

The recent escape and AI requests are implemented on the current branch:

- Flee to Germania now admits occupied or unheld de jure duchies in the seven approved kingdoms only when its target hierarchy has no human or FCL1 Blood-trait owner to displace. Direct human-held target titles and titles tied to another human player's dynasty stay excluded. This addresses the reported case where a bloodline character was replaced.
- If no eligible duchy can be selected, the decision uses an eligible county and its underlying de jure duchy, adds 1,000 gold, moves the capital, and makes every county in the destination duchy Catholic. The decision expires after 1000. It keeps direct/vassal payout rates, Feudal government, Legitimacy, and minimum-obligation vassalization under Germania.
- Ashkenazi Escape now transfers the former realm's old titles after the new destination has been granted and the player has been relocated and vassalized. The recipient is the living Caliphate holder, or a new 20-year-old Abbasid if there is no living holder. The former realm's counties adopt the recipient's culture and faith; counties in the new destination duchy instead adopt the player's culture and faith. The new Germania holdings are excluded from the old-title transfer.
- Independent landed AI Ash'ari rulers are submitted to the living Caliphate holder by a monthly enforcement effect through 1000, in addition to the AI decision. Feudal vassals receive minimum tax and levy obligations.
- The earlier spread investigation resulted in a one-time 900 burst guarded against reload repeats, with county spread allowed under human top lieges while human characters and bloodline characters stay protected from forced character conversion. The 950 and 1100 regional queues remain gradual.

These are the intended script outcomes, not runtime-confirmed results. The Ashkenazi transfer and Flee eligibility/fallback still need in-game verification on a copied save. The 900 burst also needs a fresh 890-start check and a save/reload check against duplicate execution. Script parse and runtime behavior have not been validated in CK3 during this change set.

## Latest in-game observations: unresolved AI behavior

- In a run from the 890 start, the Abbasid ruler still did not declare war on anyone during his first 15 years. This remains strange and unresolved despite the starting war-drive traits, event troops, and the retryable county-conquest kickoff intended to make him act.
- Independent AI Ash'ari rulers did not join the Islamic Caliphate as soon as possible; the expected behavior is immediate submission once eligible. This is unresolved despite the AI decision and monthly enforcement effect intended to make submission happen by 1000.
- Treat these as observed runtime failures, not as confirmation that the scripted fixes work. Next investigation should establish whether the relevant pulse/effect is firing, whether scope and eligibility conditions match the live rulers, and whether title/vassal change resolution succeeds. Check CK3 `error.log` and `game.log` while reproducing from a clean 890 start.

## Rise of Islam Situation prototype

- Added `common/situation/situations/fcl1_rise_of_islam_situation.txt`, using the export's `common/situation/situations/` folder convention. It defines one display-only `ashari_spread` sub-region and two observer groups: landed Ash'ari rulers and other landed rulers. The groups have no modifiers, callbacks, conversion effects, or player/top-liege filters, so human-held counties remain in the map region and character immunity behavior remains owned by the existing scripted spread effects.
- The sub-region is built from the same title scopes passed to the Ash'ari spread effects: `e_germany`, `k_africa`, `e_maghreb`, `k_illiria`, `e_mali`, `k_central_italy`, `e_rus`, `e_scandinavia`, `e_kanem_bornu`, `e_armenia`, `e_spain`, and `k_dacia`. `k_africa` is the mod's Numidia spread key; `k_central_italy` is the populated county scope used for Tuscia. No new geographical-region key is required.
- The Situation starts at or after 890.1.1 from game setup, with the monthly pulse as an idempotent fallback for existing saves. Its four descriptive phases are buildup, 900 burst, 950 expansion, and 1100 consolidation. Phase updates read `fcl1_ashari_spread_900_burst_complete` and dates only; they do not replace or trigger the existing conversion queues.
- UI keys are `window = fcl1_rise_of_islam`, `gui_window_name = "window_fcl1_rise_of_islam"`, and `map_mode = sub_regions`. No bespoke `.gui` widget or asset was added. In-game verification must confirm that the generic Situations UI accepts these keys, displays the phase and mapped title hierarchies, and lets a player inspect the Situation. If the window key has no generic fallback in the target CK3 build, a compatible Situation GUI/widget will be needed.
- Files to verify in-game: the Situation definition, `fcl1_ensure_rise_of_islam_situation_effect`, `fcl1_update_rise_of_islam_situation_phase_effect`, the calls in setup/monthly/yearly on-actions, and the added localization keys in `fcl1_rise_of_islam_l_english.yml`. Check start at 890, phase transition after the one-time burst, phase change at 950.1.10 and 1100.1.10, and no replay of the 900 burst.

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
6. Reproduce the Abbasid's lack of declarations over the first 15 years from the 890 start; confirm the monthly kickoff is called and inspect its war target eligibility and war-start effects.
7. Reproduce independent AI Ash'ari rulers failing to submit immediately; confirm the monthly enforcement pulse reaches them, verify the live Caliphate holder scope, and inspect title/vassal change resolution and AI decision timing.

## Related file

`FCL1_bloodlines/common/dynasties/00_abbasid_dynasty.txt` only assigns the Abbasid dynasty name and Adnanite culture; it does not itself control Ash'ari spread.
