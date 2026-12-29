# Handover: Move Holy Sites for 5 Player Faiths (`v1.1.0`)

## Context
We want to relocate Holy Sites in **`FCL1_core-export`** (`campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export`) for **5 player faiths**:
1. **Zalmoxian** (`dacian_pagan` under `dacian_religion`)
2. **Brythonic Druidism** (`briton_paganism` under `celtic_religion`)
3. **Canaanite** (`canaanite_pagan` under `canaanite_religion`)
4. **Rabbinism / Rabbinic** (`rabbinism` under `judaism_religion`)
5. **Iberic** (`iberian_pagan` under `iberic_religion`)

The user will provide the desired target locations (counties/provinces/cities/regions) in chat when launching this task.

---

## 1. Exact Files & Line References in `FCL1_core-export`

| Purpose | File Path (relative to `FCL1_core-export/`) | Key Lines / Notes |
|---|---|---|
| Faith definitions (`holy_site = ...`) | `common/religion/religion_types/IRtoCK3_all_religions.txt` | Lists the 5 `holy_site=<id>` entries per faith |
| Holy site definitions (`county`, `barony`, `character_modifier`) | `common/religion/holy_site_types/all_holy_sites.txt` | Defines county, barony, and `character_modifier` per holy site ID |
| Title hierarchy (county ↔ barony lookup) | `common/landed_titles/00_landed_titles.txt` | Use to verify exact `c_...` and de jure `b_...` keys |
| Title/barony English display names | `localization/english/CONVERTER_titles_l_english.yml` & vanilla `titles_l_english.yml` | Use to match user-named cities/provinces to CK3 `c_...` / `b_...` keys |
| Province holdings (`church_holding`, etc.) | `history/provinces/*.txt` | Check which barony in a target county is a `church_holding` (temple) or holding |
| Existing faith & holy site localization | `localization/replace/english/converter_l_english.yml` | Contains faith names and `holy_site_<id>_name` / `holy_site_<id>_effect_name` |
| New/updated holy site localization | `localization/replace/english/fcl1_holy_sites_l_english.yml` *(recommended new file, UTF-8 with BOM)* | Clean place to define new `holy_site_<id>_name` and `holy_site_<id>_effect_name` keys without touching the 30k-line `converter_l_english.yml` |
| Mod changelog (mandatory per `CLAUDE.md`) | `CHANGELOG.md` | Add concise bullets under `## v1.1.0` (`### Changed`) |

---

## 2. Current State of All 5 Faiths & Their Holy Sites

### A. Zalmoxian (`dacian_pagan`)
- **Faith block:** `IRtoCK3_all_religions.txt` lines `16600`–`16615` (`localized: "Zalmoxian"` in `converter_l_english.yml:21163`)
- **Current 5 Holy Sites (`all_holy_sites.txt` lines `583`–`589` & `4016`–`4043`):**
  1. `buridava` → `county = c_polovragi` *(no `barony =` set)* — `cultural_head_fascination_mult = 0.1`
  2. `IRtoCK3_b_alsoverecke_dacian_pagan` → `county = c_bereg`, `barony = b_alsoverecke` — `development_growth_factor = 0.1`
  3. `IRtoCK3_b_okormezo_dacian_pagan` → `county = c_marmaros`, `barony = b_okormezo` — `development_growth_factor = 0.1`
  4. `IRtoCK3_b_calarasi_dacian_pagan` → `county = c_calarasi`, `barony = b_calarasi` — `tax_mult = 0.15`
  5. `IRtoCK3_b_kizlyar_dacian_pagan` → `county = c_samiran`, `barony = b_kizlyar` — *(empty `character_modifier = {}`!)*

### B. Brythonic Druidism (`briton_paganism`)
- **Faith block:** `IRtoCK3_all_religions.txt` lines `15257`–`15396` (`localized: "Brythonic Druidism"` in `converter_l_english.yml:2616`; note `celtic_pagan` at line `15241` is `"Druidic"`, so verify if only `briton_paganism` is intended)
- **Current 5 Holy Sites (`all_holy_sites.txt` lines `3853`–`3889`):**
  1. `IRtoCK3_b_chelmsford_briton_paganism` → `county = c_essex`, `barony = b_chelmsford` — `knight_effectiveness_mult = 0.3`
  2. `IRtoCK3_b_london_briton_paganism` → `county = c_middlesex`, `barony = b_london` — `knight_effectiveness_mult = 0.3`
  3. `IRtoCK3_b_warwick_briton_paganism` → `county = c_warwickshire`, `barony = b_warwick` — `knight_effectiveness_mult = 0.3`
  4. `IRtoCK3_b_kingston_briton_paganism` → `county = c_surrey`, `barony = b_kingston` — `county_opinion_add = 5` *(currently shares `c_surrey` with Chertsey!)*
  5. `IRtoCK3_b_chertsey_briton_paganism` → `county = c_surrey`, `barony = b_chertsey` — `same_faith_opinion = 5`, `levy_reinforcement_rate = 0.025`, `vassal_opinion = -5`

### C. Canaanite (`canaanite_pagan`)
- **Faith block:** `IRtoCK3_all_religions.txt` lines `14859`–`14874` (`localized: "Canaanite"` in `converter_l_english.yml:16909`)
- **Current 5 Holy Sites (`all_holy_sites.txt` lines `3770`–`3806`):**
  1. `IRtoCK3_b_germa_canaanite_pagan` → `county = c_germa`, `barony = b_germa` — `supply_duration = 0.15`
  2. `IRtoCK3_b_djanet_canaanite_pagan` → `county = c_djanet`, `barony = b_djanet` — `county_opinion_add = 5`
  3. `IRtoCK3_b_al-fewet_canaanite_pagan` → `county = c_ghat`, `barony = b_al-fewet` — `tax_mult = 0.1`
  4. `IRtoCK3_b_misurata_canaanite_pagan` → `county = c_labda`, `barony = b_misurata` — `embarkation_cost_mult = -0.05`, `different_culture_opinion = -5`
  5. `IRtoCK3_b_waddan_canaanite_pagan` → `county = c_waddan`, `barony = b_waddan` — `embarkation_cost_mult = -0.05`, `different_culture_opinion = -5`

### D. Rabbinism / Rabbinic (`rabbinism`)
- **Faith block:** `IRtoCK3_all_religions.txt` lines `7209`–`7226`
- **Current 5 Holy Sites (`all_holy_sites.txt` lines `3574`–`3610`):**
  1. `IRtoCK3_b_jerusalem_rabbinism` → `county = c_jerusalem`, `barony = b_jerusalem` — `county_opinion_add = -30`, `different_culture_opinion = -5` *(converter penalty from desecrated/looted Imperator site!)*
  2. `IRtoCK3_b_ghazza_rabbinism` → `county = c_ghazza`, `barony = b_ghazza` — `knight_effectiveness_mult = 0.3`
  3. `IRtoCK3_b_nablus_rabbinism` → `county = c_jerusalem`, `barony = b_nablus` — `tyranny_gain_mult = -0.125` *(shares `c_jerusalem` with `b_jerusalem`!)*
  4. `IRtoCK3_b_zaiza_rabbinism` → `county = c_maab`, `barony = b_zaiza` — `monthly_martial_lifestyle_xp_gain_mult = 0.05`
  5. `IRtoCK3_b_amman_rabbinism` → `county = c_balqa`, `barony = b_amman` — `county_opinion_add = -30`, `different_culture_opinion = -5` *(converter penalty!)*

### E. Iberic (`iberian_pagan`)
- **Faith block:** `IRtoCK3_all_religions.txt` lines `15989`–`16005` (`localized: "Iberic"` in `converter_l_english.yml:9914`)
- **Current 5 Holy Sites (`all_holy_sites.txt` lines `3973`–`4007`):**
  1. `IRtoCK3_b_rameshvaram_iberian_pagan` → `county = c_madurai`, `barony = b_rameshvaram` — `monthly_martial_lifestyle_xp_gain_mult = 0.05`
  2. `IRtoCK3_b_qartajana_iberian_pagan` → `county = c_tunis`, `barony = b_qartajana` — `different_culture_opinion = 3`
  3. `IRtoCK3_b_um_sunt_iberian_pagan` → `county = c_gezira`, `barony = b_um_sunt` — `tax_mult = 0.1`
  4. `IRtoCK3_b_alti_iberian_pagan` → `county = c_alodia`, `barony = b_alti` — `county_opinion_add = 5`
  5. `IRtoCK3_b_jaffna_iberian_pagan` → `county = c_jaffna`, `barony = b_jaffna` — `same_faith_opinion = 5`

---

## 3. Implementation Rules & Gotchas

1. **Verify Exact `county` and `barony` Keys:**
   - Look up every user-requested location in `FCL1_core-export/common/landed_titles/00_landed_titles.txt` (and `CONVERTER_titles_l_english.yml` / vanilla `G:\SteamLibrary\steamapps\common\Crusader Kings III\game\localization\english\titles_l_english.yml` if the user gives an in-game/converted name).
   - If `barony = b_<barony>` is set on a holy site, **`b_<barony>` MUST be a de jure barony inside `c_<county>`** in `00_landed_titles.txt` (otherwise CK3 logs a critical holy site error and breaks the site).
   - Check `FCL1_core-export/history/provinces/` for the target county's baronies: if the county already has a `church_holding` barony, prefer pointing `barony =` to that temple barony (or ask the user if they want a specific barony / temple holding added so Grand Temples can be constructed there).
   - Avoid putting two holy sites of the **same faith** in the same county unless explicitly requested.
2. **Create Dedicated Faith-Specific Holy Site IDs (Don't Mutate Shared Sites):**
   - If an existing site like `buridava` is shared with another faith in `IRtoCK3_all_religions.txt`, do **not** change `buridava`'s county in-place (which would silently move it for other faiths); instead create a clean new key (e.g. `fcl1_<barony>_<faith>`) in `all_holy_sites.txt` and reference it in that faith's `holy_site = ...` list.
   - Include `name = holy_site_<site_id>_effect_name` inside `character_modifier = { ... }` (notice ImperatorToCK3 forgot `name = ...` inside `character_modifier` on several `IRtoCK3_b_*` blocks in `all_holy_sites.txt`!).
   - **Ask the user** whether to keep existing `character_modifier` effects when moving sites, or replace broken/negative converter penalties (such as `rabbinism`'s `-30` `county_opinion_add`, `dacian_pagan`'s empty Kizlyar modifier, and `-5` `vassal_opinion` / `different_culture_opinion` penalties) with balanced positive holy site modifiers.
3. **Localization Keys (`UTF-8 with BOM` Required!):**
   - For every new holy site ID `<site_id>` (with barony `b_<barony>`), add both keys in `FCL1_core-export/localization/replace/english/fcl1_holy_sites_l_english.yml`:
     ```yaml
     l_english:
      holy_site_<site_id>_name:0 "$b_<barony>$"
      holy_site_<site_id>_effect_name:0 "From [holy_site|E] #weak ($holy_site_<site_id>_name$)#!"
     ```
   - **CRITICAL ENCODING RULE:** CK3's `localization_reader.cpp` **drops `.yml` files completely if they lack a UTF-8 BOM (`EF BB BF`)**, and editing tools strip UTF-8 BOM! Check whether `IRtoCK3_all_religions.txt` and `all_holy_sites.txt` currently have BOM before/after editing, and write any `.yml` localization file explicitly with `New-Object System.Text.UTF8Encoding($true)`:
     ```powershell
     $utf8Bom = New-Object System.Text.UTF8Encoding($true)
     [System.IO.File]::WriteAllText($fullPath, $text, $utf8Bom)
     ```
   - Verify raw bytes `[0..2]` equal `239, 187, 191` (`0xEF, 0xBB, 0xBF`) on `.yml` files, `0` NBSP (`0xA0`), and balanced `{}` braces on all modified `.txt` files.
4. **Update `FCL1_core-export/CHANGELOG.md`:**
   - Per `CLAUDE.md` and `.claude/skills/mod-changelog-and-versioning.md`, add concise bullets under `## v1.1.0` → `### Changed` in `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/CHANGELOG.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v1.1.0/move_player_holy_sites.md` and `CLAUDE.md` thoroughly first.

I want to move the Holy Sites in `FCL1_core-export` for our 5 player faiths (`dacian_pagan` / Zalmoxian, `briton_paganism` / Brythonic Druidism, `canaanite_pagan` / Canaanite, `rabbinism` / Rabbinic, and `iberian_pagan` / Iberic) to the following locations:

- **Zalmoxian (`dacian_pagan`):** [FILL IN TARGET HOLY SITES]
- **Brythonic Druidism (`briton_paganism`):** [FILL IN TARGET HOLY SITES]
- **Canaanite (`canaanite_pagan`):** [FILL IN TARGET HOLY SITES]
- **Rabbinic (`rabbinism`):** [FILL IN TARGET HOLY SITES]
- **Iberic (`iberian_pagan`):** [FILL IN TARGET HOLY SITES]

Before editing:
1. Resolve each location I gave you to its exact CK3 `county = c_...` and `barony = b_...` keys in `FCL1_core-export/common/landed_titles/00_landed_titles.txt` (checking converted title localization in `FCL1_core-export` and vanilla CK3 if needed), and ask me to confirm if any location name is ambiguous or if you recommend cleaning up the negative/empty Imperator converter `character_modifier` penalties on those holy sites.
2. Implement the holy site updates in `FCL1_core-export` (`all_holy_sites.txt`, `IRtoCK3_all_religions.txt`, and UTF-8-BOM localization in `localization/replace/english/fcl1_holy_sites_l_english.yml`), verify balanced `{}` braces, no NBSP, and raw `EF BB BF` UTF-8 BOM bytes on `.yml` files, and update `FCL1_core-export/CHANGELOG.md`.
```
