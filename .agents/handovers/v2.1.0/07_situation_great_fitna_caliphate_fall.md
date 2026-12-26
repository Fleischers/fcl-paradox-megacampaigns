# Handover 07: New Situation / Arc — The Great Fitna & Caliphate Liberation Compact (1025–1150) (`v2.1.0`)

## Human Summary (Why We Want This Change)
Right now, `FCL1_rise-of-islam` has an intense build-up and conquest arc from 890–1000, and then in 1050 the Situation simply ends—leaving a gigantic, stable Abbasid Caliphate sitting across half the map (with human players like Israel and Albion already trapped as vassals in Session 1).

Adding a **Great Fitna / Caliphate Decline** arc (c. 1025–1150) creates the second half of the story:
- **Caliphate Overextension:** Once the golden era peaks (post-1000/1025), an overextended Caliphate begins suffering administrative strain (reduced vassal opinion, higher faction commitment, lower levy contribution from distant non-Ash'ari vassals).
- **"Forge the Liberation Compact" (For Vassal Players!):** Human vassals inside `h_islamic_caliphate` (such as Albion, Israel, or any future submitted player) get an exclusive decision/event chain to secretly coordinate a realm-wide **Liberation / Dissolution War** against the Caliph, calling in fellow co-conspirator vassals (and optionally sympathetic independent players) when they strike!

---

## 1. Exact Files & Technical Context

| Purpose | File Path | Notes |
|---|---|---|
| Existing Rise of Islam Situation | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/situation/situations/fcl1_rise_of_islam_situation.txt` | Reference for CK3 1.19 `window = situation`, `sub_regions`, `participant_groups`, `phases`, `modifier_sets`. |
| Existing Decisions & CBs | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/decisions/fcl1_rise_of_islam_decisions.txt`, `common/casus_belli_types/fcl1_rise_of_islam_wars.txt` | Check Handover 01 if `fcl1_dismantle_islamic_hegemony_cb` was already updated. |
| On-actions & pulses | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/on_action/fcl1_rise_of_islam_on_actions.txt` | Hook Situation start at `1025.1.1` (or immediately when `fcl1_rise_of_islam` ends in `1050.1.1`) if `h_islamic_caliphate` still exists and is large. |
| Localization | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/localization/english/` | All Situation UI keys (see `CHANGELOG.md` v1.3.0 for required Situation loc keys!). |

---

## 2. Design Spec (Confirm Scope with User Before Implementing)

1. **Trigger & Lifecycle (Mid-Campaign Save Compatible):**
   - Starts automatically on `yearly_global_pulse` once `current_date >= 1050.1.1` (right after `fcl1_rise_of_islam` ends—or optionally as a phase transition at `1025.1.1`), **only if** `title:h_islamic_caliphate` exists and its holder controls a large realm (e.g., `realm_size >= 150`).
   - Ends automatically when `h_islamic_caliphate` is destroyed, shrinks below `80` counties, OR `current_date >= 1150.1.1`.
2. **Situation Participant Groups & Modifiers (`fcl1_great_fitna`):**
   - **`caliph_loyalists` (Caliph + Ash'ari vassals):** Caliph gets an Overextension debuff scaling with realm size (e.g., `-15` to `-25` vassal opinion, `-15%` vassal levy contribution, `+20%` mercenary cost) to open a real window for rebellions without instant auto-deletion.
   - **`caliphate_dissidents` (Non-Ash'ari vassals + independent bordering rulers):** `+10%` military strength/levy reinforcement, cheaper faction/independence wars, and unlocked Liberation Compact decisions.
3. **"Forge the Liberation Compact" Decision Chain (Player Vassals Inside the Caliphate):**
   - **Decision 1 — `fcl1_join_liberation_compact_decision`:** Available to any human vassal of `h_islamic_caliphate` (cost: `250` prestige). Marks the player with `fcl1_liberation_compact_member` and notifies other Caliphate player vassals so they can join the conspiracy.
   - **Decision 2 — `fcl1_launch_liberation_war_decision`:** Available once at least 1 player is in the Compact (and `current_date >= 1025.1.1` or during the Great Fitna). Launches a custom **Caliphate Liberation War** (`fcl1_caliphate_liberation_cb`) against `h_islamic_caliphate.holder`:
     - Automatically calls all other `fcl1_liberation_compact_member` vassals (and willing disgruntled AI king/duke vassals with opinion `< 0`) as `add_attacker`.
     - Optionally lets external human players who rival the Caliph receive an event to join or send gold/troops.
     - **On Victory:** Every attacking vassal becomes independent (preserving their titles), AND if war leader chose "Shatter the Hegemony" (or if enough vassals joined), destroys `h_islamic_caliphate` just like `fcl1_dismantle_islamic_hegemony_cb`.
     - **On Defeat:** Attacker pays war reparations + truce, **without** violating Rule 2.15 (never unlands players).

---

## 3. Verification Checklist
- Check every Situation localization key required by CK3 1.19 (reference `fcl1_rise_of_islam_l_english.yml` so no raw keys show in the Situation window).
- Test compatibility with Handover 01 (don't duplicate Dismantle CB logic; reuse or cleanly complement it).
- Verify UTF-8 BOM (`EF BB BF`) on `.yml` and `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `FCL1_rise-of-islam/CHANGELOG.md` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/07_situation_great_fitna_caliphate_fall.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to design and implement **The Great Fitna / Shattering of the Caliphate** (1025/1050–1150) inside `FCL1_rise-of-islam`, giving human vassals inside the Islamic Caliphate (like Albion and Israel) a coordinated Liberation Compact war and applying balanced Overextension pressure to an oversized Caliphate.

Before editing:
1. Inspect `fcl1_rise_of_islam_situation.txt` and `fcl1_rise_of_islam_wars.txt` (including any Handover 01 updates already present).
2. Present a concise design proposal (exact start date: 1025 vs 1050, Overextension modifiers, Liberation Compact victory outcomes: independence-only vs full hegemony shatter) and ask me to confirm.
3. Implement cleanly with full mid-campaign save compatibility, verify UTF-8 BOM & braces, and update `FCL1_rise-of-islam/CHANGELOG.md`.
```
