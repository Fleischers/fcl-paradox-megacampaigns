# FCL1 MP Rules & RP QoL (`v1.0.0`)

Lightweight, mid-campaign-save-compatible companion submod for the **FCL1** Crusader Kings III `1.19.0.6` multiplayer campaign. Implements zero vanilla file overwrites—all features use standalone modular files and `on_action` hooks only.

## Installation (Paradox Launcher)

After merging this submod into `v3.0.0`, copy the repo-local launcher descriptor into your CK3 mod folder:

```powershell
Copy-Item "C:\Users\fleis\Documents\src\fcl-paradox-megacampaigns\campaign-2026-07-12-the-first\game-2-ck3\mod\FCL1_mp-rules-qol.mod" "$env:USERPROFILE\Documents\Paradox Interactive\Crusader Kings III\mod\FCL1_mp-rules-qol.mod"
```

Then enable **FCL1 MP Rules & RP QoL** in your Paradox Launcher playset *after* **FCL1 core export**.

## Features & Design Notes

1. **Rule 1.6 — Advisory 6-Month RP War Ultimatum (`fcl1_rp_ultimatum_interaction`)**
   - Available between human players regardless of diplomatic range (`use_diplomatic_range = no`).
   - Sends an immediate notice event (`fcl1_mp_rules.0001`) to the target player and broadcasts a world notice (`fcl1_mp_rules.0002`) to all other human players.
   - Applies the visible **advisory** modifier `fcl1_ultimatum_waiting` (180 days), then fires `fcl1_mp_rules.0003` after 180 days to apply `fcl1_ultimatum_ready` (365 days).
   - Tracks targets in a 545-day per-target variable list so a player can send independent notices to multiple players without spamming the same target. Does **not** hard-block the Declare War UI (safe for ally calls, Crusades, and story wars).

2. **Rule 1.8 — Catholic Rome Guard (`on_war_started` hook)**
   - Detects offensive non-civil, non-Great-Holy-War wars declared by Catholic human players whose `target_titles` include `title:c_roma` or any de jure title above it (e.g., `d_latium`, `k_central_italy`, `e_western_roman_empire`) while the defender (or a vassal below them) holds `title:c_roma`.
   - Fires `fcl1_mp_rules.0010` **1 day after war start** (guarded by `trigger = { exists = scope:fcl1_rome_war }` so vanished wars do not fire a stale alert):
     - **Option A:** Honor Rule 1.8 — end the war via `white_peace`. If the player delayed clicking until after seizing Rome (directly or via a vassal), Option A automatically falls through to Option B's penalty and alert.
     - **Option B:** Override Rule 1.8 — `-1,000` Piety, 10-year `fcl1_rome_violation_modifier` (`-1.0` monthly Piety, `-25` clergy opinion), `-60` decaying Papal opinion (`fcl1_rome_guard_papal_outrage_opinion`, 15 years), and a world alert (`fcl1_mp_rules.0011`) to all other human players.

3. **Rules 2.13–2.14 — Anti-Murder & Small-Dynasty Protection**
   - CK3 1.19 does **not** expose an `on_scheme_added` on-action, and overriding `00_scheme_triggers.txt` / `murder_scheme.txt` creates heavy patch-maintenance risk.
   - Instead, this submod hooks **`quarterly_playable_pulse`** (gated to `is_ai = no`) and **`on_scheme_discovered`** to scan `every_targeting_scheme` and call `end_scheme = yes` on any active `murder` scheme targeting:
     - a human player (`is_ai = no`),
     - a close family member of any human player, or
     - a living member of any dynasty that contains a living human player and has fewer than `10` living members.
   - Scanning `every_targeting_scheme` on protected characters catches unlanded and baron schemers without scanning thousands of AI rulers every quarter.
   - **Trade-off:** Worst-case detection latency for an undiscovered murder scheme is ~1 quarter (3 months), well inside typical multi-phase murder durations; however, an unusually fast single-quarter scheme could theoretically resolve before the next pulse.

4. **Rule 2.18 — Exile Sanctuary (`fcl1_exile_sanctuary_decision`)**
   - Player-only emergency fallback available before `1444.1.1` when landed and losing at least one primary defensive land-taking war (`attacker_war_score >= 25`, excluding `independence_faction_war`) that would leave the player with zero sub-realm counties outside the war's target titles or their de jure titles above.
   - Ends all qualifying losing unlanding primary defensive wars via `white_peace`, applies the 5-year `fcl1_exile_sanctuary_modifier` (`-25` enemy hostile scheme success chance), broadcasts `fcl1_mp_rules.0020` to all human players, and enters a 5-year cooldown.

5. **Session Ledger Exporter (`fcl1_export_session_ledger_decision`)**
   - Zero-cost, no-cooldown, repeatable player-only decision.
   - Writes structured `[FCL1_LEDGER]` lines to `debug.log` for every human player (`Year`, `Name`, `Title`, `RealmSize` = `sub_realm_size`, `Gold`, `Income`, `Troops` = `current_military_strength`, `Faith`, `Culture`, `DynastyLiving`) and immediately clears all temporary `fcl1_ledger_*` variables (zero save bloat).

## Extracting `[FCL1_LEDGER]` Lines from `debug.log`

> **Prerequisite:** CK3 only writes `debug_log` output to `debug.log` when launched with the **`-debug_mode`** launch option (Steam → Properties → Launch Options → `-debug_mode`).

CK3 writes `debug.log` to:

```text
%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\logs\debug.log
```

To extract the latest ledger snapshot in PowerShell:

```powershell
Select-String -Path "$env:USERPROFILE\Documents\Paradox Interactive\Crusader Kings III\logs\debug.log" -Pattern "\[FCL1_LEDGER\]" | Select-Object -ExpandProperty Line
```
