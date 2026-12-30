# Changelog

## v1.0.0

### Added
- New standalone submod `FCL1_old-gods-defense` (`FCL1 Old Gods Defense League`) giving explicit Imperator: Rome / ancient religions (Hellenism, Canaanite, Celtic, Paleo-Balkan, Iberic, Scythian, Germanic, Judaism, Kushitism, North African, Anatolian, Armenian, Arabic, Mesopotamian, Basque, Caucasian, and Zoroastrianism — including any player-reformed or custom descendant faiths) a mid-campaign save-compatible defensive counter-mechanic when targeted by a Great Holy War (Crusade or Jihad).
- Decision `fcl1_call_defenders_ancient_faith_decision` ("Call the Defenders of the Ancient Faith"), available once per active Great Holy War (`undirected_great_holy_war` or `directed_great_holy_war`) to eligible primary defenders (`ai_check_interval = 3`, short-circuiting on `is_at_war = yes`):
  - Costs 250 Piety (waived if the defender has less than 250 Piety so rulers are never soft-locked).
  - Raises a war-bound (`inheritable = no`) defensive army that automatically disbands when the Great Holy War ends. Human defenders receive ~30% of the attacking coalition's military strength surplus, clamped to `[3000, 15000]` levies plus scaled `armored_footmen`, `pikemen_unit`, and `bowmen` Men-at-Arms. AI defenders receive a toned-down 50% version clamped to `[2000, 7500]` levies plus scaled Men-at-Arms.
- "Pact of the Old Gods" defensive call-in event (`fcl1_ogd.0001`) sent to independent rulers (`county+` for human players, `duchy+` for AI) within diplomatic range who practice an eligible ancient/Imperator religion or carry an Imperator Bloodline trait (excluding the attacker's faith, active war participants, attacker allies, rulers allied in war to any war attacker, and rulers at war with any war defender), with stale-event guards on live war/primary defender state and three choices:
  - **Join the Defense!** (joins the war via `add_defender`, `+250` Piety, `+30` mutual opinion for 20 years; cross-faith distant AIs without a border or Imperator bloodline strongly prefer neutrality).
  - **Send Secret Subsidies** (`-200` Gold to send `+200` Gold to the current primary defender, `+15` defender opinion for 15 years).
  - **Stay Neutral** (no penalty).
- Victory reward hooked into `on_war_won_defender`: an ancient/Imperator-faith primary defender who wins a Great Holy War receives the 20-year **Bulwark of the Old Gods** character modifier (`+1.0` monthly Piety, `+10` same-faith opinion, `+1.0` monthly Prestige) along with chronicle events for the victor (`fcl1_ogd.0002`) and other players (`fcl1_ogd.0003`).
- English localization in `localization/english/fcl1_old_gods_defense_l_english.yml`.
