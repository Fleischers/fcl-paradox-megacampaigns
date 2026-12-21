# FCL1 `v2.1.0` Agent Handovers Index

This folder contains standalone, agent-ready handover briefs for planned `v2.1.0` balancing fixes, Imperator: Rome carryover features (Artifacts & Great Wonders), and new mid/late-game megacampaign systems.

Each file starts with a **Human Summary** (why we want the change) followed by **Exact Files & Technical Context**, **Implementation Spec**, **Save-Compatibility & Verification Checklist**, and a **Ready-to-Paste Prompt** for launching an independent agent.

> **Important (Mid-Campaign Save Compatibility):** The CK3 campaign is already underway (see `campaign-2026-07-12-the-first/game-2-ck3/EVENTS.md`). Unless noted otherwise, every handover requires changes to work cleanly when loaded into an **existing mid-campaign save**, not only on a fresh 890 start.

---

## Part 1 — Balancing & Edge-Case Fixes (Recommended First)

| # | File | Target Mod(s) | Summary |
|---|---|---|---|
| 01 | `01_caliphate_balance_and_player_dismantle.md` | `FCL1_bloodlines`, `FCL1_rise-of-islam` | Curb Caliphate opinion/dev/levy snowballing, close the Abbasid marriage exploit, and unlock `Dismantle Islamic Hegemony` for human players. |
| 02 | `02_bloodlines_secondary_rebalance.md` | `FCL1_bloodlines` | Bring underpowered secondary traits (`Tuscia`, `Greater Iberia`, `Armenia`) and `blood_of_the_winner` up to parity with other bloodlines. |
| 03 | `03_explayer_returns_balance_and_fixes.md` | `FCL1_rise-of-islam` | Prevent returned ex-player realms from being auto-vassalized by the Caliphate, tone down Pass 4–5 MaA doomstacks vs. players, cap to 1/year, and add player funding/denounce choices + post-victory stabilization. |
| 04 | `04_decisions_and_events_polish.md` | `FCL1_rise-of-islam` | Protect submitted vassals' religious/revocation rights, reconcile the 100x escape gold gap, fix `Decolonize` tiny-empires & gold printing, and resolve the unreachable `fcl1_islam.0001` defense event. |

## Part 2 — Imperator: Rome Carryover (Artifacts & Great Wonders)

| # | File | Target Mod(s) | Summary |
|---|---|---|---|
| 05 | `05_imperator_artifacts_import.md` | `FCL1_core-export` or new `FCL1_imperator-legacy` | Extract notable Imperator treasures from `FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome` + iconic campaign relics from `game-1-imperator-rome/EVENTS.md` and spawn them as CK3 artifacts (save-compatible). |
| 06 | `06_imperator_great_wonders_import.md` | `FCL1_core-export` or new `FCL1_imperator-legacy` | Extract player/historical Great Works (`tomb_of_sveshtari_gw`, `argead_palace`, `wonder_colossus`, `gw_*`) from the final Imperator save and add them as balanced CK3 special buildings (save-compatible). |

## Part 3 — New Campaign Arcs & Multiplayer RP Systems

| # | File | Target Mod(s) | Summary |
|---|---|---|---|
| 07 | `07_situation_great_fitna_caliphate_fall.md` | `FCL1_rise-of-islam` | Post-1025 Caliphate decline arc: Overextension debuffs + *"Forge the Liberation Compact"* decision chain for Caliphate vassal players (Albion, Israel, etc.). |
| 08 | `08_situation_qalai_scythia_steppe_storm.md` | `FCL1_rise-of-islam` or new submod | Lore-driven 1200–1300 Steppe Crisis led by nomadic `Qalai Scythia` (`e_IR_Qalai`, `house_vaisali_kasake`) marching west to reclaim ancestral Scythia. |
| 09 | `09_situation_dusk_of_feudalism_eu4_bridge.md` | New submod (`FCL1_late-game` / `FCL1_rise-of-islam`) | 1380–1444 Pre-EU4 transition Situation with clean border/exclave consolidation (Rule 2.2), core investment decisions, and late-game anti-blobbing. |
| 10 | `10_mp_rules_and_rp_qol_mod.md` | New submod (`FCL1_mp-rules-qol`) | Lightweight MP RP & Rules QoL mod: 6-month RP war ultimatum interaction (Rule 1.6), Catholic Rome guard (Rule 1.8), anti-player-elimination protections (Rules 2.13–2.18), and `game.log` session ledger exporter. |
| 11 | `11_old_gods_defense_league.md` | `FCL1_rise-of-islam` or new submod | Counter-Crusade / Anti-Jihad defensive pact & event army option for non-Abrahamic Imperator faiths (Italic, Hellenic, Canaanite, Druidic, Zalmoxian, Rabbinism). |

---

## Notes on Parallel Execution
- **Can run in parallel without file conflicts:** `02` (`FCL1_bloodlines` non-Muhammad traits), `05` / `06` (if placed in a new `FCL1_imperator-legacy` submod), `10` (new `FCL1_mp-rules-qol` submod).
- **Share files in `FCL1_rise-of-islam` (run sequentially or coordinate merges):** `01`, `03`, `04`, `07`, `08`, `11`.
- Remember: per `CLAUDE.md`, every agent modifying mod files must update each touched mod's `CHANGELOG.md` and preserve UTF-8 BOM (`EF BB BF`) on `.yml` and edited `.txt` script files.
