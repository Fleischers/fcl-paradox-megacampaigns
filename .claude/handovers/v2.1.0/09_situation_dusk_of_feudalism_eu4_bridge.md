# Handover 09: New Situation — Dusk of the Middle Ages / Pre-EU4 Bridge (1380–1444) (`v2.1.0`)

## Human Summary (Why We Want This Change)
The final 60 years of a CK3 → EU4 megacampaign (1380–1444) often suffer from two opposite problems: either players are bored sitting on giant blobs with 50,000+ gold, OR ugly bordergore and stray exclaves ruin the EU4 map conversion (Rule 2.2 & Rule 2.18).

Adding a **Dusk of the Middle Ages (1380–1444)** Situation turns the endgame into an intentional bridge into EU4:
- **Clean Border & Exclave Consolidation:** Unlocks a clean, repeatable late-game **Release Distant Exclaves / Decolonize** decision (honoring Rule 2.2) that creates sensible Kingdom/Duchy buffer states (never 1-county titular Empires) and rewards Prestige/Development in your core capital.
- **Core Realm Investment (EU4 Dev/Building Sink):** Gives wealthy late-game players meaningful gold sinks to invest in homeland development, universities, ports, and centralized administration (which carry over directly as higher base tax/production/manpower in `CK3toEU4`!).
- **Gentle Late-Medieval Overextension:** Optional anti-blobbing pressure on mega-empires (`realm_size >= 200+`) so Europe/Mediterranean enters 1444 with multiple competitive EU4 Great Powers instead of 2–3 world-spanning blobs.

---

## 1. Exact Files & Technical Context

| Purpose | File Path | Notes |
|---|---|---|
| Existing Situation pattern | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/situation/situations/fcl1_rise_of_islam_situation.txt` | Reference for CK3 1.19 Situation structure and localization keys. |
| Existing Decolonize decision (early version) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/decisions/fcl1_rise_of_islam_decisions.txt` (`L166-L339`) | Reference for non-de-jure vassal release logic (note Handover 04 fixes for tier capping and gold scaling!). |
| Campaign rules (Exclaves & 1444 EU4 export) | `rules/game-2-crusader-kings-3.md` | Rule 2.2 (anti-exclave), Rule 2.18 (all players must be landed in 1444 for EU4 export). |

---

## 2. Design Spec (Confirm Scope with User Before Implementing)

1. **Packaging:** Ask whether to place in a new submod (`FCL1_late-game` or `FCL1_eu4-bridge`) or inside `FCL1_rise-of-islam`.
2. **Situation Lifecycle (`fcl1_dusk_of_feudalism`, 1380–1444):**
   - Triggers on `yearly_global_pulse` when `current_date >= 1380.1.1` (mid-campaign save compatible).
   - **Phase 1 — Centralization & Consolidation (1380–1420):**
     - Boosts development growth (`+15%`) and lowers building construction time (`-15%`) to encourage tall homeland building before EU4.
     - Unlocks **Late-Game Border Consolidation** decision (grant independence to non-de-jure / distant exclave vassals in exchange for capital development progress + Prestige + 10-year truce, capped at Kingdom tier).
   - **Phase 2 — Eve of the Modern World (1420–1444):**
     - Fires a global narrative event announcing the approaching 1444 transition.
     - Unlocks **"Charter the Grand Treasury / Royal Academy / Naval Arsenals"** one-time gold-sink decisions (`2,000–5,000` gold → permanent capital county development boost & modifier so surplus CK3 gold converts cleanly into EU4 province development!).
     - Optional **Imperial Overextension** modifier for realms above a user-chosen county threshold (e.g., `realm_size >= 250`) to encourage releasing autonomous marches/vassals before EU4.
3. **1444 Pre-Export Health Check Event (1443.1.1):**
   - Fires a reminder notification to human players checking Rule 2.18 (landed status, primary title, clean borders) ahead of the final CK3 session.

---

## 3. Verification Checklist
- Verify all Situation UI localization keys (saved as UTF-8 BOM `EF BB BF`).
- Verify `change_development_level` / `change_development_progress` syntax in CK3 1.19.
- Confirm mid-campaign save compatibility (can be added cleanly even in 1350+).
- Update `CHANGELOG.md` (and `descriptor.mod` + launcher `.mod` if creating a new submod per `CLAUDE.md`).

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/09_situation_dusk_of_feudalism_eu4_bridge.md`, `rules/game-2-crusader-kings-3.md`, `CLAUDE.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to create the **Dusk of the Middle Ages / Pre-EU4 Bridge (1380–1444)** Situation to make late CK3 engaging and produce clean, fun realms for our `CK3toEU4` export.

Before writing mod files:
1. Ask me to confirm: (a) target mod vs new submod, (b) whether to include Imperial Overextension penalties (and at what `realm_size` threshold), and (c) which gold-sink / border-consolidation decisions I want included.
2. Implement cleanly with full mid-campaign save compatibility, verify CK3 1.19 Situation syntax, UTF-8 BOM, and balanced braces, and update `CHANGELOG.md`.
```
