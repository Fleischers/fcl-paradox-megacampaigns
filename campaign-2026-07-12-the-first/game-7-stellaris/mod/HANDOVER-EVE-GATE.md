# Handover — EVE Gate Extragalactic Cluster (FCL1 Stellaris Mod)

> **Status:** Parked for a dedicated brainstorming & design session.  
> **Origin:** `campaign-2026-07-12-the-first/game-7-stellaris/mod/IDEAS.md` — *"за галактикою, в окремому кластері зробити EVE gate, котра веде до фракцій з EVE Online."*

---

## 1. Core Concept

Outside the main FCL1 megacampaign galaxy (which contains 10 human player empires, 5–10 HOI4 AI human remnants, historical Fallen Empires, and Marauders — with **0 random aliens**), an isolated **extragalactic star cluster ("New Eden")** sits beyond the galactic rim.

A single ancient wormhole/gateway — **The EVE Gate** — is visible in the main galaxy from Day 1 as a dormant, locked anomaly. Around **Mid-Game (~2325–2350)**, players can study and re-stabilize it, opening a doorway into an EVE Online–inspired frontier.

---

## 2. Proven Stellaris Technical Foundation (MP-Safe)

- **Isolated Cluster Geometry:** Spawn 15–25 systems far outside the main galactic disc using `spawn_system` with explicit high X/Y coordinates (`hyperlane = none` to the main galaxy; internal hyperlanes only inside New Eden).
- **Locked Custom Bypass:** Define `eve_gate_bypass` in `common/bypass/` (`connection_type = scripted_connection`) linking a single EVE Gate landmark in the main galaxy to the New Eden entry system.
- **Gated Unlock:** Lock traversal behind `potential = { has_global_flag = eve_gate_opened }`, unlocked via a mid-game galactic Situation or cooperative/competitive research chain (*"Stabilizing the EVE Gate"*).

---

## 3. Three Design Archetypes to Evaluate in the Dedicated Session

### Option A — The Four Empires of New Eden *(Living Diplomatic Frontier)*
Opening the EVE Gate reveals **4 active, mid-game-strength human empires** descended from a lost ancient human diaspora:
- **Amarr Empire:** Fanatic Spiritualist / Authoritarian — imperial theocracy (armor & energy weapons).
- **Caldari State:** MegaCorp, Materialist / Militarist — corporate oligarchy (shields & missiles).
- **Gallente Federation:** Fanatic Egalitarian / Xenophile — democratic federation (carriers & drones).
- **Minmatar Republic:** Militarist / Egalitarian — fast kinetic raiders with deep rivalry against Amarr.

*Gameplay vibe:* Sparks a "Scramble for New Eden" right as main-galaxy borders solidify — alliances, trade, proxy wars, or conquest. Runs cleanly alongside vanilla Endgame Crises.

### Option B — New Eden + Triglavian / Sleeper Crisis Twist *(Escalating Threat)*
Starts like Option A (or a weakened version of the 4 empires), plus a sealed inner pocket (*Pochven / Anoikis*). Pushing too deep into New Eden — or hitting Late-Game — awakens the **Triglavian Collective** (or **Sleeper/Drifter Autonomous Fleets**) pouring out through the EVE Gate as a custom crisis (either replacing a vanilla Endgame Crisis or acting as a dramatic late-midgame crisis before the final vanilla crisis).

### Option C — The Shattered Gate *(Ruined Relic & Megastructure Vault — Lowest MP Lag)*
The collapse of the ancient EVE Gate wiped out the four empires long ago. New Eden is a hostile treasure vault guarded by **Sleeper / Rogue Drone Leviathan-tier fleets**, packed with EVE-themed archaeological sites, unique relics, ruined megastructures, and 1–2 neutral enclaves (*Sisters of EVE* / *Jove Observatory*).

*Gameplay vibe:* Zero extra late-game AI empire lag, minimal scripting overhead, and turns control of the EVE Gate chokepoint into a fierce MP flashpoint.

---

## 4. Open Questions for the Dedicated EVE Gate Session

1. **Archetype pick:** Option A (living diplomacy), Option B (crisis twist), or Option C (ruined treasure vault / lowest lag)?
2. **Lore bridge to FCL1:** How did New Eden's humans leave Earth in *our* alt-history timeline? (e.g., a secret pre-HOI4 wormhole expedition, an ancient Ptolemaic/Abbasid lost ark, or a parallel-universe timeline bleed?)
3. **Gate placement in the main galaxy:** Near the galactic core (contested by all 10 players), on the rim, or multiple unstable wormholes like the L-Gates?
4. **Unlock mechanic:** First-player race (whoever finishes the Situation/insights first gets first-mover advantage) vs. galaxy-wide synchronized opening?
5. **Visual & audio scope:** Vanilla human portraits/shipsets with EVE-inspired color palettes & custom emblems, or dedicated custom ship/flag assets?
6. **Balance against our 2.0x–2.5x slow pacing:** Exact mid-game target year and fleet strength scaling so New Eden feels threatening without wiping unprepared players.
