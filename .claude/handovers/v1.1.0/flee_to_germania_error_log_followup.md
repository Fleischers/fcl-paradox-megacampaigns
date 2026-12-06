# Handover: `Flee to Germania` error.log follow-up (`v1.1.0`)

## Context
After commit `b0e9636` ("Fix Flee to Germania and Ashkenazi Escape decisions"), a human player used `fcl1_flee_to_germania_decision` in CK3 `1.19.0.6`. Prince Archippos (Zalmoxian/Macedonian) ended in the Jarldom of Silesia, but still held the **County of Shaki** (Caucasus), an old land that should have been surrendered. Earlier versions did not leave old titles behind.

Mod: `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam`. Log analysed: uploaded `error.log` (session around 01:25-01:55).

## Errors found (all in `fcl1_flee_to_germania_*`)
Line numbers refer to the committed (`b0e9636`) files.

| # | Error | Where | When | Verdict |
|---|-------|-------|------|---------|
| 1 | `Event target link 'duchy' returned an unset scope` | `fcl1_rise_of_islam_effects.txt` ~756 (`fcl1_flee_to_germania_effect`) | On real execution of the effect | **Real bug**, likely cause of leftover Shaki |
| 2 | `Fetched title or corresponding title of fetched province is of too high a tier from scope 'duchy'` | same ~756 | On real execution | **Real bug**, same cause |
| 3 | `Scoped object of type 'landed_title' is not valid (null ...)` | `fcl1_rise_of_islam_triggers.txt` 226 (`fcl1_flee_germania_fallback_county_eligible_trigger`), via `fcl1_flee_germania_any_fallback_county_trigger` and decision `is_valid` | While building the decision tooltip (and `is_valid` evaluation) | Real, probably a county with no `de_jure_liege` |
| 4 | `Failed to fetch variable for 'fcl1_flee_saved_legitimacy' due to not being set` and `Value of wrong type ... Got value of type 'none'` (115x) | effect, near the final `add_legitimacy` block | Tooltip building only (the variable is set inside the effect, tooltips do not run it) | Harmless tooltip noise, but could be guarded |
| 5 | `Data error in loc string 'current_date_trigger'` | decision `is_shown`/`is_valid` | Tooltip building | Vanilla-style noise from `current_date <= 1000.12.31`; check only if it spams |

## Probable root cause of the leftover county (errors 1-2)
In the surrender block I skip titles inside the destination duchy with:

```
NOR = {
    this = scope:fcl1_flee_target_duchy
    duchy = scope:fcl1_flee_target_duchy
}
```
used in `random_held_title`, the county `every_held_title`, and the higher-title/barony `every_held_title`. The `duchy` link is invalid for:
- counties/baronies with no de jure duchy (`returned an unset scope`);
- duchy/kingdom/empire titles (`too high a tier`).

CK3 evaluates the failing trigger as false/error, so the title can escape the surrender loop. Shaki is the likely victim.

## Changes already made (uncommitted, after `b0e9636`)
1. **Sweep widened:** the second pass (`fcl1_flee_surrender_higher_change`) no longer filters on tier, so any leftover county, duchy+ title or barony outside the destination goes to the landed fallback character.
2. **`duchy` link removed.** Before surrendering, the effect now adds the destination duchy and every title in its de jure hierarchy to the list `fcl1_flee_destination_titles`; the three limits now use `NOT = { is_in_list = fcl1_flee_destination_titles }`.
3. **`exists = de_jure_liege`** added to `fcl1_flee_germania_fallback_county_eligible_trigger` (before the `de_jure_liege = { ... }` block) to address error 3. Unverified: the user suspects this line alone did not help; it only addresses the tooltip error, not the Shaki leftover.
4. BOM re-applied to all `common/*` files; brace counts balanced.

## To verify in game (user is relaunching now)
- Use the decision with a human player holding several counties in different duchies/kingdoms, including a county with no de jure duchy if one exists, and a county in another realm's de jure area.
- Confirm no title outside the destination duchy remains on the character, including baronies.
- Re-read `error.log`: errors 1 and 2 must be gone. Error 3 should be gone; if not, find which county has a null `de_jure_liege` and note it.

## Open ideas if Shaki still survives
- Confirm Shaki is in `every_held_title` at all (it may be held via a different mechanism, e.g. a title obtained through a vassal change after the surrender, or a `landless`/`domicile` title). Check the timing relative to `change_liege` and `resolve_title_and_vassal_change`.
- Check whether `change_title_holder` with `type = granted` silently skips titles under a pending `create_title_and_vassal_change` that was already resolved; use a fresh change per pass.
- Consider guarding the tooltip noise (error 4) with `if = { limit = { has_variable = fcl1_flee_saved_legitimacy } ... }` as `fcl1_ashkenazi_escape_decision` already does.
- Make sure `NOT = { is_in_list = ... }` is evaluated in the title scope (it is, inside `every_held_title`), and that `add_to_list` from the duchy scope lands on the same list as the one read from the player's `every_held_title` (the Ashkenazi effect relies on this same pattern with `fcl1_escape_new_destination_titles`).

## Invariants to keep
- `fcl1_is_bordering_or_under_islamic_ruler_trigger` and its tooltip in the decision's `is_valid`.
- `clan_government` on the Caliph in `fcl1_rise_of_islam_setup_effect`.
- UTF-8 BOM on all `.txt`/`.yml` scripts; no NBSP; balanced braces (see `.claude/skills/mod-changelog-and-versioning.md`).
</parameter>
</invoke>
