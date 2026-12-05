# FCL1_rise-of-islam changes

## v1.1.0

- make more vassal relations bonuses for Islam rulers
- include Islamic Caliphate Hegemony heartland in Rise of Islam Situation, move final consolidation phase to 1000 with a 1050 Situation end date, and apply -0.1 monthly prestige plus a -20% faith conversion cost bonus to non-Ash'ari participant rulers during active spread phases
- attach independent AI Ash'ari ruler submission directly to the 900 and 950 Rise of Islam Situation phases (900-1000) and fix `fcl1_rise_islam_ruler_effects_concept` Phase Effects localization
- give starting Caliph Clan government (unlocking County/Duchy Conquest and Clan Invasion CBs), start `story_conqueror` after lobby so `conqueror` actively launches wars instead of applying `-100 ai_war_chance`, add a castle holding with Camelry in `b_ad-dathina`, and fix `blood_of_muhammad_development_modifier` (+1000% Development Growth) and monthly Caliphate pulse hooks by replacing dead `monthly_global_pulse` with `on_game_start_after_lobby`, Situation `on_monthly`, and `quarterly_playable_pulse`
- cancel active wars with the Islamic Caliphate (or its vassals) inconclusively when submitting to the Caliphate
- require bordering an Islamic ruler (or their vassal) or having an Islamic liege to activate `Flee to Germania`

## v1.0.6

- Initial mod upload to Steam Workshop