---
name: ck3-de-jure-title-hierarchy
description: Diagnose and change CK3 de-jure title hierarchies in the converted mod, including region-driven prefectures and game-start overrides.
---

# Change CK3 de-jure title hierarchies

Use this skill when asked to move a CK3 kingdom or duchy under an empire,
prefecture, or other de-jure parent in the converted campaign mod.

## Core rule

The visible hierarchy can be affected by several independent data sources:

- `common/landed_titles`: static title nesting and de-jure structure.
- `history/titles`: date-specific title history. A `liege` entry is not a
  substitute for checking the de-jure title tree.
- `map_data/geographical_regions`: region membership used by custom systems,
  including Roman prefecture setup and formation.
- `common/on_action`, scripted effects, decisions, and events: runtime effects
  that can reassign de-jure lieges and override the static tree.

Do not assume changing one layer changes the others. Trace the behavior that
produces the user's actual in-game result before editing.

## Workflow

1. **Resolve the requested IDs.** Search for the kingdom, duchy, and intended
   parent in the final converted mod. Confirm each title exists; do not infer
   IDs from their localized names. If a displayed name does not match an ID,
   check the title's `cultural_names` and the matching base-game title
   localization before assuming the title is missing or creating a new ID.
2. **Inspect the static tree.** In
   `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/common/landed_titles/`,
   locate the title definitions and their nesting. Check county-to-duchy
   membership too if the request changes counties. Search for duplicate title
   definitions or alternate mod files that can affect load order.
3. **Trace runtime reassignments.** Search the affected IDs and
   `set_de_jure_liege_title` across `common/on_action`,
   `common/scripted_effects`, decisions, and events. Follow the call chain and
   execution order, especially `on_game_start`. Reuse the existing
   `fcl1_custom_game_start_effects` hook when a game-start override is needed;
   do not add a competing hook without a reason.
4. **Inspect region-driven systems.** If the parent is a Roman prefecture, find
   the corresponding `irtock3_rome_empire_division_*` region in
   `map_data/geographical_regions/irtock3_all_regions.txt`. Check the
   prefecture formation effect (notably
   `irtock3_form_roman_prefecture_effect`) and any UI or scripted logic that
   derives its kingdom list from that region. Move only the affected duchies
   from the old division to the intended one; do not leave them in both
   divisions. Region membership is separate from the static title tree.
5. **Check title history separately.** Update `history/titles` only when the
   requested start-date holder or liege also needs to change. Do not treat a
   history `liege` value as proof that the de-jure parent is correct.
6. **Make the smallest coherent change.** Update every source that the traced
   behavior actually uses, while preserving unrelated regions, title
   assignments, and user changes. Check decisions that intentionally move the
   title so they do not conflict with the requested behavior.
7. **Verify the exact result.**
   - Confirm the static parent chain and the game-start assignment.
   - Confirm the affected duchies belong to the intended division and no
     longer belong to the old division.
   - Search for invalid or duplicate title references and inspect the diff.
   - Run `git diff --check` and any focused repository checks available.
   - If the game is available, check CK3 logs for title/script errors and
     confirm `debug.log` mounts the exact mod directory that was edited.
     Do not infer a stale mod copy without verifying the mounted path.
8. **Set testing expectations.** A game-start effect applies to a new campaign,
   not an existing save. State this clearly and do not claim in-game
   verification unless the game was actually tested.

## Diagnostic pattern

If a title is nested under the desired empire in `common/landed_titles` but
appears under another prefecture in-game, do not repeat the static edit
blindly. First compare the prefecture division regions and trace game-start
reassignments. In the Thessalonika case, the static tree alone was insufficient:
`d_thessalonika` and `d_thessaly` were still in Illyrici's division, and no
explicit game-start assignment put `k_thessalonika` under Orientis. Correcting
both sources aligned the runtime hierarchy and the prefecture region data.
