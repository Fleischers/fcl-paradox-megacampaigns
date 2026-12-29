# Handover 04: Decisions & Wave Events Polish (`FCL1_rise-of-islam`, `v2.1.0`)

## Human Summary (Why We Want This Change)
Four smaller but important polish/balance issues were found in `FCL1_rise-of-islam` decisions and wave events:
1. **Submitted vassals lack religious & revocation protection:** When a player uses `Submit to the Islamic Caliphate` (as Rabbinic Israel and Catholic Albion already did in session 1!), their feudal contract sets tax/levy obligations to `0`, but does **not** grant `religious_rights_protected` or `title_revocation_rights_protected`—leaving them exposed to hostile-faith title revocation or demand-conversion spam from the AI Caliph.
2. **100x gold payout gap between escape decisions:** `Flee to Germania` pays 1% per surrendered title (`2` gold/county) + `1,000` flat gold, while `Ashkenazi Escape` still pays 100% (`200` gold/county, `1,500`/kingdom, `3,000`/empire + 20% of all vassal titles)—potentially printing 5,000–15,000+ gold. Also, `README.md` still documents the old rates.
3. **`Decolonize` creates 1-county titular Empires & prints gold:** Releasing non-de-jure vassals elevates *every* released vassal to your own primary title tier (so an Emperor releasing a 1-county count creates a **1-county Emperor** with 1,000 gold; releasing 5 counts costs 1,000 gold total and spawns 5,000 gold out of thin air). It also expires after `900.12.31`, right when players may still want border-cleaning later for Rule 2.2 / EU4 prep.
4. **Unreachable player defense event (`fcl1_islam.0001`):** The 900/950/1000 invasion CB triggers `fcl1_islam.0001` (pagan player converts to Catholic/Orthodox for defense troops), but `fcl1_islamic_wave_target_trigger` requires `top_liege = { is_ai = yes }`, so a human player can almost never see it.

---

## 1. Exact Files & Line References

| Purpose | File Path | Key Lines |
|---|---|---|
| Submit, Decolonize, Ashkenazi Escape, Flee decisions | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/decisions/fcl1_rise_of_islam_decisions.txt` | `L1-L87` (Submit), `L166-L339` (Decolonize), `L477-L832` (Ashkenazi), `L834-L869` (Flee) |
| Escape gold payout helpers & Flee effect | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_effects/fcl1_rise_of_islam_effects.txt` | `L345-L436` (100% vs 1% payouts), `L519-L867` (Flee) |
| Wave target trigger | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_triggers/fcl1_rise_of_islam_triggers.txt` | `L1-L34` (`fcl1_islamic_wave_target_trigger`) |
| Wave CB & defense event trigger | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/casus_belli_types/fcl1_rise_of_islam_wars.txt` | `L82-L90` (`fcl1_islam.0001`) |
| Defense event definition | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/events/fcl1_rise_of_islam_events.txt` | `L3-L42` |
| Mod README (outdated payout & 1100 docs) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/README.md` | `L16-L17` |

---

## 2. Proposed Fixes (Confirm Preferences with User Before Editing)

1. **Religious & Title Revocation Protection on Submission (Plus Retroactive Fix for Ongoing Save!):**
   - In `fcl1_submit_to_islamic_caliphate_decision` (`L77-L84`), when `government_has_flag = government_is_feudal`, also set:
     - `vassal_contract_set_obligation_level = { type = religious_rights level = 1 }` (verify exact vanilla contract type/level in CK3 1.19 `common/vassal_contracts/feudal.txt`!)
     - `vassal_contract_set_obligation_level = { type = title_revocation_rights level = 1 }`
   - Add a small one-time player decision or safe pulse/tooltip option (e.g., **"Petition the Caliph for Dhimmi/Protected Status"**) so players who *already* submitted in Session 1 (Israel, Albion) can retroactively receive protected religious/revocation rights without re-submitting!
2. **Reconcile Escape Gold Payouts:**
   - Ask the user whether `Ashkenazi Escape` should be brought down to match `Flee to Germania` (e.g., `1,000` flat gold + scaled title compensation capped around `2,500–3,000` total) OR whether `Flee to Germania` should be raised slightly (e.g., `10%–20%` rates instead of `1%`).
   - Update `FCL1_rise-of-islam/README.md` so documentation matches the actual script.
3. **Fix `Decolonize` Tier & Gold Scaling:**
   - Instead of always creating a titular title equal to `root.primary_title.tier`, elevate released vassals to **at most one tier above their current tier, capped at `tier_kingdom`** (or keep counties as duchies and duchies as kingdoms—never creating 1-county Emperors!).
   - Scale released vassal starter gold to their realm size (e.g., `100` gold per county, min `200`, max `1,000`) so it doesn't print 5,000+ gold for tiny counts.
   - Ask the user whether to extend `current_date <= 900.12.31` (or remove the date cap / add a 10-year cooldown) so players can use Decolonize throughout CK3 to keep borders clean for Rule 2.2 & EU4 export.
4. **Resolve `fcl1_islam.0001`:**
   - Either expose this conversion-for-defense-troops option as a **defensive decision** for pagan human players whenever they are defending against *any* war declared by the Islamic Caliphate holder (`h_islamic_caliphate`), OR cleanly deprecate the dead `on_declaration` hook if player wave targeting is intentionally disabled.

---

## 3. Verification Checklist
- Verify exact CK3 1.19 feudal vassal contract keys (`religious_rights`, `title_revocation_rights`) against vanilla `game/common/vassal_contracts/` before scripting.
- Ensure mid-campaign save compatibility (especially retroactive protection for already-submitted players).
- Check UTF-8 BOM (`EF BB BF`) on `.yml` and modified `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `FCL1_rise-of-islam/CHANGELOG.md` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/04_decisions_and_events_polish.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to fix 4 polish/balance issues in `FCL1_rise-of-islam`:
1. Add religious + title revocation protection to `fcl1_submit_to_islamic_caliphate_decision` (plus a save-compatible way for players who already submitted in Session 1 to claim it).
2. Reconcile the payout gap between `fcl1_ashkenazi_escape_decision` and `fcl1_flee_to_germania_decision` and sync `README.md`.
3. Fix `fcl1_decolonize_decision` so it doesn't spawn 1-county titular Empires or print excessive gold (and check whether to extend its 900 deadline).
4. Resolve the unreachable `fcl1_islam.0001` pagan-defense event (either wire it to a decision when defending against the Caliphate or clean it up).

Verify CK3 1.19 vassal contract keys first, ask me to confirm my preferences on items 2–4, then implement, verify UTF-8 BOM & braces, and update `FCL1_rise-of-islam/CHANGELOG.md`.
```
