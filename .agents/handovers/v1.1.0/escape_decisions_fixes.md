# Handover: Fix `Flee to Germania` & `Ashkenazi Escape` Decisions (`v1.1.0`)

## Context
In `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam`, two player relocation decisions allow escaping Caliphate expansion into Germania:
1. **`fcl1_flee_to_germania_decision`** — visible to human players through `1000.12.31` and enabled (`is_valid`) once they either border an Islamic ruler (or their vassal) or have an Islamic liege (`fcl1_is_bordering_or_under_islamic_ruler_trigger`), relocating into one of 7 allowlisted kingdoms (`k_bohemia`, `k_germania_superior`, `k_belgia`, `k_frisia`, `k_saxony`, `k_denmark`, `k_central_germania`).
2. **`fcl1_ashkenazi_escape_decision`** — available to the Rabbinic `k_israel` human player, transferring the old Israel realm to the Caliphate holder (or a newly spawned 20-year-old Abbasid) after relocating into Germania.

Static script inspection and CK3 `1.19.0.6` `error.log` testing uncovered several bugs across:
- `common/decisions/fcl1_rise_of_islam_decisions.txt`
- `common/scripted_effects/fcl1_rise_of_islam_effects.txt`
- `common/scripted_triggers/fcl1_rise_of_islam_triggers.txt`
- `localization/english/fcl1_rise_of_islam_l_english.yml`

> **Important Repo Invariants (Do Not Break):**
> - **Preserve `fcl1_is_bordering_or_under_islamic_ruler_trigger`** (and its `custom_tooltip` `fcl1_flee_to_germania_islamic_border_or_liege_tt`) in `fcl1_flee_to_germania_decision`'s `is_valid`.
> - **Preserve `clan_government` on the Caliph** in `fcl1_rise_of_islam_setup_effect` (`fcl1_rise_of_islam_effects.txt` lines 58–61); only the escaping player relocating to Germania should switch to `feudal_government`.

---

## 1. Bugs to Fix in `Flee to Germania`

1. **Broken Capital Selection (`fcl1_rise_of_islam_effects.txt`, `fcl1_flee_to_germania_effect`):**
   - Currently, when a duchy is chosen (non-fallback path), `scope:fcl1_flee_target_duchy` picks `fcl1_flee_target_capital` using `random_in_de_jure_hierarchy = { limit = { tier >= tier_barony exists = holder } }`.
   - Because `tier_barony` matches baronies (`b_...`), this selects a barony 60%–80% of the time instead of a county (`c_...`), causing `set_realm_capital = scope:fcl1_flee_target_capital` to fail!
   - **Fix:** Select `tier = tier_county` (and pick from `holder = root` after resolving `fcl1_flee_germania_change`, or `exists = holder` county before grant).
2. **Broken Old-Title Surrender Loop (`fcl1_rise_of_islam_effects.txt`, `fcl1_flee_to_germania_effect`):**
   - Currently, `every_held_title` collects baronies (`b_...`), counties (`c_...`), duchies (`d_...`), kingdoms (`k_...`), and empires (`e_...`) into `fcl1_flee_surrendered_titles`, and spawns a **separate** generated character for every single title—trying to split counties from their capital baronies and give duchy/kingdom/empire titles to 0-county characters!
   - Also, `is_shown`/`is_valid` does not exclude `this = title:e_germany.holder` (so the Germanian Emperor himself can click `Flee to Germania` and surrender `e_germany`!).
   - **Fix:**
     - Exclude `this = title:e_germany.holder` in `fcl1_flee_to_germania_decision` (`is_shown` and `is_valid`).
     - Compute gold payouts across all held titles (barony through empire) and vassal titles first (preserving the exact 1x / 0.2x rates).
     - Surrender **each directly held `tier_county`** to a newly generated local character (granting a county automatically transfers its capital barony; save one generated character as a fallback recipient for higher titles, or `destroy_title` / transfer `tier >= tier_duchy` titles only after granting counties so no landless character receives a higher title).
     - Guard against surrendering titles inside `scope:fcl1_flee_target_duchy` if the fleeing player somehow already held land there.
3. **De Jure vs. De Facto Germania Realm Checks (`fcl1_rise_of_islam_triggers.txt`):**
   - `fcl1_flee_germania_destination_duchy_trigger` checks `empire = title:e_germany`, which checks the duchy's **de jure** empire rather than whether its holder is actually inside Germania's realm (`holder = { top_liege = title:e_germany.holder }`). That can steal duchies held by a foreign empire (e.g., Tuscia/Rome/Scythia) inside de jure Germania while rejecting Germania-held vassal duchies in `k_denmark` or `k_belgia`.
   - Meanwhile, `fcl1_flee_germania_fallback_county_eligible_trigger` has **no** Germania/independent realm check at all, and requires `de_jure_liege = { exists = holder }` (blocking fallback counties whose underlying de jure duchy is unheld!).
   - **Fix:**
     - In `fcl1_flee_germania_destination_duchy_trigger`, replace `empire = title:e_germany` with `holder = { top_liege = title:e_germany.holder }`.
     - In `fcl1_flee_germania_fallback_county_eligible_trigger`, require the county (and its `de_jure_liege` if held) to be either under `title:e_germany.holder` (`holder = { top_liege = title:e_germany.holder }`) or independent (`holder = { is_independent_ruler = yes }`), and wrap `de_jure_liege` holder checks in `trigger_if = { limit = { exists = holder } ... }` so counties under an unheld duchy can also use the fallback while still protecting Bloodline and human/human-dynasty holders.

---

## 2. Bugs to Fix in `Ashkenazi Escape`

1. **Invalid Culture Scope in `create_character` (Confirmed in `error.log`):**
   - `error.log`: `Failed to find a valid event target link 'adnanite' at file: common/decisions/fcl1_rise_of_islam_decisions.txt (fcl1_ashkenazi_escape_decision:effect)`.
   - **Fix:** Change `culture = adnanite` → `culture = culture:adnanite`, and change `dynasty = dynasty:100721` → `house = house:house_fcl1_abbasid` so the fallback 20-year-old Abbasid joins the exact Abbasid house and gets Adnanite culture (fixing `set_county_culture = scope:caliph_recipient.culture` as well).
2. **Zero-County / Instant Game-Over Bug When AI Duke Holds No Personal County in the Duchy:**
   - `fcl1_ashkenazi_escape_eligible_duchy_trigger` checks `any_in_de_jure_hierarchy = { tier = tier_county exists = holder }`, which passes even when all counties inside the duchy are held by vassal counts and the duke holds his personal county *outside* the duchy.
   - Then `fcl1_ashkenazi_escape_decision` only grants counties where `holder = scope:fcl1_escape_duke` — granting **0 counties** to the player, skipping `fcl1_escape_capital`, transferring all old Israel counties to `scope:caliph_recipient`, and causing an immediate game over!
   - **Fix:** Require in `fcl1_ashkenazi_escape_eligible_duchy_trigger` (using `save_temporary_scope_as = escape_duchy_check`) that `holder` personally holds at least one county in that duchy (`any_in_de_jure_hierarchy = { tier = tier_county holder = scope:escape_duchy_check.holder }`), OR if none is held by the duke, also grant an AI-held non-human/non-bloodline county inside the duchy so `root` is guaranteed `>= 1` county and a valid `scope:fcl1_escape_capital` before surrendering old titles.
3. **Missing Feudal Government, Tribal-to-Castle Conversion & Tooltip Contract Guard:**
   - Unlike `Flee to Germania`, `Ashkenazi Escape` never converts `tribal_holding` provinces in acquired counties to `castle_holding` (with building-level replacement) and never sets `change_government = feudal_government` + removes `tribal_authority_*` laws before applying `vassal_contract_set_obligation_level = { type = feudal_government_taxes level = 0 }`.
   - Also, in **both** `fcl1_flee_to_germania_effect` and `fcl1_ashkenazi_escape_decision`, `vassal_contract_set_obligation_level` currently runs when hovering the decision tooltip while `is_independent_ruler = yes`, spamming `error.log`.
   - **Fix:** Apply the same tribal-to-castle province conversion, `change_government = feudal_government`, and tribal-authority cleanup used in `fcl1_flee_to_germania_effect`, and guard `vassal_contract_set_obligation_level` behind `is_independent_ruler = no` and `government_has_flag = government_is_feudal` in both escape paths (matching `fcl1_submit_to_islamic_caliphate_decision`).
4. **Missing Bloodline / Human-Dynasty / Germania-Liege Safeguards & Barony Dump:**
   - Add Bloodline (`fcl1_has_bloodline_trait_trigger`) and human / human-dynasty protections to `fcl1_ashkenazi_escape_fallback_county_eligible_trigger` (and check human-dynasty protection on the duke in `fcl1_ashkenazi_escape_eligible_duchy_trigger`, while still allowing human vassals inside the duchy if intended per README, or protecting their direct titles from seizure).
   - Require the target duchy/county to be under `title:e_germany.holder` or independent so foreign empires are not stripped of land.
   - *(Ask user if unclear: confirm whether `Ashkenazi Escape` should keep its 4-kingdom allowlist `k_germania_superior`, `k_frisia`, `k_saxony`, `k_central_germania` or use `Flee to Germania`'s 7 kingdoms.)*
   - When transferring `fcl1_escape_old_realm_titles` to `scope:caliph_recipient`, only call `change_title_holder` on `tier >= tier_county` (keep `tier_barony` in the gold calculation only!) so minor city/temple baronies remain with their mayors/priests under the transferred counties instead of dumping dozens of wrong-holding baronies into the Caliph's personal domain.

---

## 3. Docs, Encoding & Changelog (`CLAUDE.md`)
- Note: `picture`, `ai_check_interval = 0`, and `confirm_text` on both escape decisions were already added in an earlier `v1.1.0` commit — keep them intact.
- Fix stale wording in `FCL1_rise-of-islam/README.md` check #8 (which mistakenly says `Ashkenazi Escape` converts destination counties to Catholic instead of the player's culture and faith, and update any stale `Flee to Germania` eligibility wording to mention the Islamic border/liege requirement).
- **Critical UTF-8 BOM Warning:** File-editing tools strip the `EF BB BF` UTF-8 BOM header, and CK3's `localization_reader.cpp` **completely drops** `.yml` localization files without a UTF-8 BOM! After all edits, rewrite any BOM-less `.txt`/`.yml` gameplay files in `FCL1_rise-of-islam` using `New-Object System.Text.UTF8Encoding($true)` (`[IO.File]::WriteAllText($path, $text, $utf8Bom)`) and run the byte/NBSP/brace check in `.claude/skills/mod-changelog-and-versioning.md`.
- Update `FCL1_rise-of-islam/CHANGELOG.md` under `## v1.1.0` (`### Changed` / `### Fixed`) following `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v1.1.0/escape_decisions_fixes.md` thoroughly, then inspect:
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/decisions/fcl1_rise_of_islam_decisions.txt`
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_effects/fcl1_rise_of_islam_effects.txt`
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_triggers/fcl1_rise_of_islam_triggers.txt`
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/localization/english/fcl1_rise_of_islam_l_english.yml`

Implement all fixes in Sections 1, 2, and 3 of `.claude/handovers/v1.1.0/escape_decisions_fixes.md` for `Flee to Germania` and `Ashkenazi Escape` (ask me first only if you need confirmation on the 4-kingdom vs 7-kingdom allowlist for `Ashkenazi Escape`). Verify UTF-8 with BOM, no non-breaking spaces, balanced braces `{}`, update `README.md` and `CHANGELOG.md`, and summarize your changes.
```
