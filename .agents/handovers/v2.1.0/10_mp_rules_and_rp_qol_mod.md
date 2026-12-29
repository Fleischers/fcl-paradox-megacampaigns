# Handover 10: Multiplayer RP & Rules Companion Submod (`FCL1_mp-rules-qol`, `v2.1.0`)

## Human Summary (Why We Want This Change)
Our CK3 multiplayer ruleset (`rules/game-2-crusader-kings-3.md`) relies on manual Discord policing for several high-impact RP and anti-elimination rules, and session ledgers in `EVENTS.md` currently have to be compiled by hand.

A lightweight, standalone **`FCL1_mp-rules-qol`** companion submod can gently support our exact rules in-game without getting in the way:
1. **Rule 1.6 — In-Game 6-Month RP War Ultimatum:** A targeted character interaction (*"Deliver Diplomatic Ultimatum"*) against another human player that broadcasts a dramatic world event, applies a visible 180-day countdown flag/modifier, and records the RP notice in-game.
2. **Rule 1.8 — Catholic Rome Guard:** Prevents Catholic human players from accidentally declaring Conquest/Claim wars on `c_roma` (or shows a clear red tooltip explaining Rule 1.8).
3. **Rules 2.13–2.18 — Anti-Player-Elimination Soft Safeguards:**
   - Blocks hostile murder/abduction schemes targeting human players (or members of human dynasties with `<10` living members), preventing accidental rule breaks or AI cheese.
   - Emergency **"Exile Sanctuary"** fallback decision/event if an AI unexpectedly threatens to unland a human player's final county before 1444.
4. **Session Ledger Exporter:** An on-demand debug/admin decision (or yearly log hook) that writes every human player's realm size, gold, monthly income, military strength, faith, culture, and living dynasty count cleanly to CK3's `game.log` / `debug.log` so writing weekly `EVENTS.md` / Discord reports takes 30 seconds.

---

## 1. Exact Files & Technical Context

| Purpose | File Path | Notes |
|---|---|---|
| Campaign rules source of truth | `rules/game-2-crusader-kings-3.md` | Rules `1.6`, `1.8`, `2.13`, `2.14`, `2.15`, `2.16`, `2.18`. |
| Weekly session reports format | `campaign-2026-07-12-the-first/game-2-ck3/EVENTS.md` & `game-1-imperator-rome/EVENTS.md` | Shows what metrics we record per player. |
| New submod location | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_mp-rules-qol/` | Needs `descriptor.mod`, `CHANGELOG.md`, `README.md`, and launcher `.mod` sync per `CLAUDE.md`. |
| Vanilla CK3 1.19 interactions & schemes reference | `G:\SteamLibrary\steamapps\common\Crusader Kings III\game\common\character_interactions\` & `common\schemes\scheme_types\` *(check local install)* | Always verify override scope—avoid overwriting huge vanilla files if a clean scripted trigger / modular file works! |

---

## 2. Implementation Spec (Keep It Modular & Low-Conflict!)

1. **Feature 1 — RP War Ultimatum (`common/character_interactions/fcl1_rp_ultimatum_interaction.txt`):**
   - `is_shown`: `scope:actor = { is_ai = no }`, `scope:recipient = { is_ai = no NOT = { this = scope:actor } }`.
   - `on_accept`:
     - Sets a character flag/variable on `scope:actor` targeting `scope:recipient` (e.g., `fcl1_ultimatum_sent_to` for `540` days, with a 180-day waiting timestamp or two-stage modifier: `fcl1_ultimatum_waiting` for 180 days → `fcl1_ultimatum_ready` for 365 days).
     - Fires an event to `scope:recipient` (and an optional toast/news event to all other human players!) announcing the 6-month RP war notice.
   - *Design choice to confirm with user:* Should this be **advisory/flavor-only** (visible modifier + world announcement) or **hard-enforced** (blocking player-vs-player war declaration without the 180-day ultimatum)? Advisory is usually safer against edge cases like joining ally/crusade wars!
2. **Feature 2 — Catholic Rome Guard (Rule 1.8):**
   - Check the cleanest, lowest-conflict way in CK3 1.19 (avoiding duplicating all vanilla CB files!): e.g., a lightweight `on_war_started` warning event + heavy piety/opinion penalty or auto-invalidation alert if a Catholic human player declares offensive war directly targeting `title:c_roma`, OR check `common/scripted_triggers/` war-declaration hooks if vanilla exposes a clean shared trigger.
3. **Feature 3 — Anti-Murder / Small-Dynasty Protection (Rules 2.13–2.14):**
   - Check vanilla CK3 1.19 `common/scripted_triggers/00_scheme_triggers.txt` (e.g., `can_start_scheme` / `murder_scheme_valid_trigger` or `is_valid_as_agent` / scheme override) to block player-initiated murder schemes against human players, their close family, and members of human dynasties with `< 10` living members (`dynasty = { any_dynasty_member = { is_ai = no } count < 10 }`).
   - Also check `execute_prisoner_interaction` / `force_to_take_vows` only if a clean hook exists without breaking vanilla updates.
4. **Feature 4 — Session Ledger Logger (`common/decisions/fcl1_ledger_logger_decision.txt`):**
   - Simple player/host-only decision (zero cost, no cooldown, hidden from AI, optionally gated by a toggleable game rule or `is_ai = no`) that runs `every_player = { debug_log = "..." }` printing a structured line (`[FCL1_LEDGER] Year=... | Name=... | Title=... | RealmSize=... | Gold=... | Troops=... | Faith=... | Culture=... | DynastyLiving=...`) to `debug.log` / `game.log`!
   - Also provide a tiny helper script or instructions showing where CK3 writes the log (`%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\logs\debug.log`).

---

## 3. Verification Checklist
- **Avoid overwriting big vanilla files** wherever possible so CK3 patches and `FCL1_core-export` stay conflict-free.
- Mid-campaign save compatible: can be enabled/disabled mid-campaign cleanly.
- Verify UTF-8 BOM (`EF BB BF`) on `.yml` and `.txt` files, `0` NBSP, balanced `{}` braces.
- Create `FCL1_mp-rules-qol/descriptor.mod`, `CHANGELOG.md`, `README.md`, and sync `%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\FCL1_mp-rules-qol.mod` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/10_mp_rules_and_rp_qol_mod.md`, `rules/game-2-crusader-kings-3.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to build a lightweight, conflict-free companion submod `FCL1_mp-rules-qol` supporting our CK3 multiplayer rules and session reporting:
1. In-game **6-Month RP War Ultimatum** interaction (Rule 1.6) with world notification.
2. **Catholic Rome Guard** (Rule 1.8) without overriding dozens of vanilla CB files.
3. **Anti-Murder / Small-Dynasty Protection** (Rules 2.13–2.14) + optional pre-1444 Exile Sanctuary safety net (Rule 2.18).
4. **Session Ledger Logger** decision outputting clean player stats to CK3 logs for weekly `EVENTS.md` / Discord reports.

Before editing:
1. Check CK3 1.19 vanilla triggers/on_actions so we pick the lowest-conflict hooks.
2. Ask me to confirm which features should be advisory vs hard-enforced and which ones I want in `v1.0.0` of `FCL1_mp-rules-qol`.
3. Implement cleanly (mid-campaign save compatible), verify UTF-8 BOM & braces, and set up `descriptor.mod`, launcher `.mod`, and `CHANGELOG.md`.
```
