# FCL1 Rise of Islam Handover

Updated: 2026-12-02

## Project

`FCL1_rise-of-islam` is a companion CK3 submod for `FCL1_export` and optional `FCL1_bloodlines`, located at `game-2-ck3/mod/FCL1_rise-of-islam`. It is intended to load after its dependencies. The main implementation notes and broad in-game checklist are in that mod's `README.md`.

## Work completed

- Added the Islamic Caliphate Hegemony, its de jure empire links, and the Abbasid Ash'ari starting ruler in Najd. The startup effect grants the starting stats, legitimacy, prestige, event troops, and Ash'ari faith in the capital county.
- Added the Mecca capital relocation hook and ensured the Abbasid house/Blood of Muhammad setup via the Bloodlines integration.
- Added 900, 950, and 1100 invasion waves with dynamic target eligibility and yearly retry behavior. The 950 wave creates an Ash'ari adventurer-general. Player pagan defenders can choose Catholicism or Orthodoxy for a war-bound defense army.
- Added regional Ash'ari county/ruler conversion scheduling, region-specific player notifications, and FCL1 bloodline exclusions.
- Added the submit-to-Caliphate option, Ashkenazi Escape, and Flee to Germania. Flee relocation supports eligible Germanian and independent duchies, title payouts, minimum obligations, Feudal government, and Legitimacy preservation.
- Diagnosed Abdallah's passive AI behavior: the logs did not explain a refusal. He already had `brave` and `ambitious`; a custom Conqueror's Drive trait and a retryable county-conquest kickoff were added. The kickoff checks monthly from 891 through 892 and avoids protected, Ash'ari, and human-led target realms.
- Modified script/localization files use UTF-8 with BOM; recent static checks found balanced braces and no trailing whitespace.

## Ash'ari spread: current behavior and issue to verify

The spread queue is in `common/scripted_effects/fcl1_rise_of_islam_effects.txt`, in `fcl1_process_monthly_ashari_spread_effect`.

- **900 batch:** starts on the first monthly pulse that sees `current_date >= 900.1.10`. It processes one region per pulse: Germania (50%), Numidia (65%), Maghreb (55%), Illyria (50%), Mali (50%), then Tuscia (one eligible county plus two separate 50% attempts). With month-start pulses, the first qualifying pulse may be February 900; the six regions should finish around mid-900.
- **950 batch:** Rus (33%), Scandinavia (33%), Kanem Bornu (33%), Greater Armenia (10%), Iberia (10%), Dacia (10%), one region per pulse after 950.1.10.
- **1100 batch:** Mali, Kanem Bornu, and Maghreb at 5% each, one region per pulse after 1100.1.10.
- These are per-county random chances, not percentages of population. A county must be non-Ash'ari, its holder must lack every trait checked by `fcl1_has_bloodline_trait_trigger` (including `blood_of_muhammad`), and its top liege must be AI. The effect sets county faith and the county holder's character faith; it does not convert an entire population or every character in a realm. Tuscia's helper changes county faith only.
- The yearly invasion is separate from the regional queue. It needs an eligible pagan AI target; winning its invasion CB changes the faith of one random county in the target title's de jure hierarchy. It is not a mass-conversion wave.
- **Potential late-save skip:** at/after 901.1.1, if the 900 invasion global variable exists and the legacy migration flag does not, the monthly effect marks the 900 spread complete to prevent replay. A save first loaded or updated after 900 may therefore skip the regional queue rather than backfill it.
- **Notification mismatch to check:** the spread effect calls the notification effect regardless of whether any county actually converted. The README says regions without conversions do not receive events, but the current effects do not appear to gate notifications on a successful conversion.
- **Player-vassal nuance to check:** county conversion checks whether the *top liege* is AI, not whether the county holder is AI. A human vassal under an AI liege can therefore pass this test unless excluded by the Blood-trait condition.

The current user reported waiting until 910 and seeing little Ash'ari spread. No runtime test has established which case applies. If the submod was active before 900, the full 900 queue should have run by roughly mid-900, but low eligible-county counts and independent random rolls can produce sparse results. If the mod was enabled/updated after 901 and the invasion flag is already present, the migration guard may explain the absence of catch-up.

## Next actions

1. **Check the spread in-game first.** On a copy of a save that had the mod active before 900, inspect county faiths after each monthly pulse from the first pulse on/after 900.1.10 through the Tuscia pulse. Record conversions by region and distinguish county faith changes from ruler faith changes.
2. Compare that with a 910 save where the mod was enabled or updated after 900. Check whether `fcl1_rise_of_islam_wave_900`, `fcl1_ashari_spread_900_complete`, and `fcl1_ashari_spread_900_legacy_migrated` explain a skipped queue. Review CK3 `error.log` and `game.log` for script parse/unknown-scope errors.
3. Decide whether late-loaded saves should catch up missed 900 conversions or intentionally skip them. Current behavior intentionally avoids replay but can suppress the entire queue when the mod was added late.
4. Decide whether to fix the notification mismatch and whether human county holders under AI lieges should be excluded. Update the implementation and README only after the intended behavior is confirmed.
5. Continue runtime checks for the 950 and 1100 batches, invasion target eligibility, the 891-892 Abdallah kickoff, and the player relocation decisions. Do not treat static brace/BOM checks as in-game validation.

## Related file

`FCL1_bloodlines/common/dynasties/00_abbasid_dynasty.txt` only assigns the Abbasid dynasty name and Adnanite culture; it does not itself control Ash'ari spread.
