# FCL1 EU4 Bridge

Standalone CK3 1.19 submod for the **Dusk of Feudalism (`1380`–`1444`)** Situation, designed to smooth the final six decades of the campaign and prepare clean, well-developed realms for `CK3toEU4` export (honoring Rules 2.2 and 2.18).

## Features

- **Mid-Campaign Save Compatible:** Automatically starts `fcl1_dusk_of_feudalism` on the next `yearly_global_pulse` once `current_date >= 1380.1.1` (or immediately on game start if starting on/after `1380.1.1`). Enters Phase 2 directly if added on/after `1420.1.1`, and ends cleanly on `1445.1.1` so it stays active through `1444.11.11`.
- **Phase 1 — Centralization & Consolidation (`1380`–`1420`):**
  - `+15%` development growth and `-15%` building construction time for landed rulers.
  - **Late-Game Border Consolidation** decision for independent human rulers (`5`-year cooldown): release eligible non-de-jure AI direct vassals (buffer states capped at `tier_kingdom`, never creating 1-county Emperors; `10`-year anti-exploit re-release protection and safety guards for war, human sub-vassals, Heads of Faith, Holy Orders, and Mercenaries) for scaled Prestige, capital development progress (up to `+200` per use), and a 10-year mutual truce.
- **Phase 2 — Eve of the Modern World (`1420`–`1444`):**
  - Retains the `+15%` development growth and `-15%` building construction time buffs.
  - Global narrative event (`fcl1_eu4_bridge.0001`).
  - **Imperial Overextension** Situation modifier via the `overextended_realms` participant group for independent realms with `realm_size >= 250` (`-10` vassal opinion, `-10%` domain tax, `-10%` vassal tax), cleared immediately if the realm drops below `250`.
  - Three one-time gold sinks:
    - **Charter the Grand Treasury** (`2,500` gold)
    - **Found the Royal Academy** (`3,500` gold)
    - **Commission the Naval Arsenals** (`4,000` gold; targets capital if coastal, otherwise premier coastal realm county)
- **1443.1.1 Pre-Export Health Check:** Fires `fcl1_eu4_bridge.0002` to human players reminding them of Rule 2.18 (landed status, valid primary title, clean borders).

## Installation & Load Order

1. Copy `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_eu4-bridge.mod` into:
   `%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\`
2. Load after **FCL1 core export** (only declared dependency; does not depend on `FCL1_rise-of-islam` or `FCL1_bloodlines`).
