# Handover 02: Bloodlines Secondary Traits & Winner Trait Rebalance (`v2.1.0`)

## Human Summary (Why We Want This Change)
Across the 11 Imperator-era bloodlines in `FCL1_bloodlines`, several secondary traits and the Imperator winner trait are noticeably weaker than the rest:
- **`blood_of_tuscia_secondary`** gives *only* `defender_advantage = 1` (one single tiny modifier, while every other nation gets two meaningful bonuses).
- **`blood_of_greater_iberia_secondary`** gives `monthly_income_mult = 0.01` (+1% income is virtually invisible) + `coastal_advantage = 2`.
- **`blood_of_armenia_secondary`** gives `mountains_advantage = 1` (compare `+3` terrain advantage on Germania and Numidia) + `+5%` diplomacy lifestyle XP.
- **`blood_of_the_winner`** (Tuscia's reward for winning Imperator: Rome!) gives *only* `monthly_prestige = 0.1` (+1.2 prestige/year).

This handover brings all 11 regional secondary bloodlines and `blood_of_the_winner` to fun, flavorful parity without creating power creep.

---

## 1. Exact Files & Line References

| Purpose | File Path | Key Lines |
|---|---|---|
| All bloodline trait definitions | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/common/traits/00_bloodlines.txt` | `L166-L331` (`blood_of_the_winner` + 11 regional `*_secondary` traits) |
| English localization (verify if descriptions mention exact numbers) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/localization/english/` | Check trait names & descriptions |
| Bloodlines skill reference | `.claude/skills/ck3-bloodlines.md` | Design conventions & CK3 1.19 modifier rules |
| Mod changelog (mandatory per `CLAUDE.md`) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/CHANGELOG.md` | Under open version / `## [Unreleased]` |

---

## 2. Current Side-by-Side Comparison (`00_bloodlines.txt`)

| Trait | Current Modifiers | Assessment |
|---|---|---|
| `blood_of_the_winner` | `monthly_prestige = 0.1` | Too weak for winning Game 1 |
| `blood_of_tuscia_secondary` | `defender_advantage = 1` | Only 1 weak stat; clearly underpowered |
| `blood_of_greater_iberia_secondary` | `monthly_income_mult = 0.01`, `coastal_advantage = 2` | `0.01` income is tiny |
| `blood_of_armenia_secondary` | `mountains_advantage = 1`, `diplomacy_lifestyle_xp_gain_mult = 0.05` | Terrain bonus lags behind Germania/Numidia (`+3`) |
| `blood_of_albion_secondary` | `embarkation_cost_mult = -0.15`, `character_travel_speed = 10` | Solid, thematic |
| `blood_of_belgia_secondary` | `build_speed = -0.05`, `garrison_size = 0.05` | Solid, thematic |
| `blood_of_dacia_secondary` | `dread_baseline_add = 5`, `light_cavalry_maintenance_mult = -0.10` | Solid, thematic |
| `blood_of_scythia_secondary` | `movement_speed = 0.05`, `character_travel_safety = 10` | Solid, thematic |
| `blood_of_numidia_secondary` | `desert_advantage = 3`, `owned_hostile_scheme_success_chance_add = 5` | Strong benchmark |
| `blood_of_macedon_secondary` | `cultural_head_fascination_mult = 0.05`, `different_culture_opinion = 3` | Strong benchmark |
| `blood_of_israel_secondary` | `monthly_piety_gain_mult = 0.05`, `enemy_hostile_scheme_phase_duration_add = minor_scheme_phase_duration_malus_value` | Solid, thematic |
| `blood_of_germania_secondary` | `prowess = 2`, `forest_advantage = 3` | Strong benchmark |

---

## 3. Suggested Parity Targets (Confirm with User Before Editing)
- **`blood_of_tuscia_secondary`:** `defender_advantage = 3` + a thematic second bonus fitting Italic/Tuscan urban builders (e.g., `development_growth_factor = 0.05` or `fort_level = 1` or `build_gold_cost = -0.05`).
- **`blood_of_greater_iberia_secondary`:** `monthly_income_mult = 0.05` (up from `0.01`) + `coastal_advantage = 3`.
- **`blood_of_armenia_secondary`:** `mountains_advantage = 3` (up from `1`) + `diplomacy_lifestyle_xp_gain_mult = 0.05` (or `+0.08`).
- **`blood_of_the_winner`:** `monthly_prestige = 0.25`, `monthly_dynasty_prestige_mult = 0.05`, and/or `legitimacy_gain_mult = 0.05` (subtle, prestigious, non-broken).
- *(Do NOT touch `blood_of_muhammad*` here—that is handled in Handover 01.)*

---

## 4. Implementation Rules & Verification
- Check every modifier key against CK3 1.19 valid character trait modifiers (see `.claude/skills/ck3-bloodlines.md` and vanilla `common/traits/`).
- Mid-campaign save compatible: updating trait modifier values in `00_bloodlines.txt` automatically updates all living holders on load.
- Verify balanced `{}` braces, UTF-8 BOM (`EF BB BF`) on `.yml` and modified `.txt` files, and update `FCL1_bloodlines/CHANGELOG.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/02_bloodlines_secondary_rebalance.md`, `.claude/skills/ck3-bloodlines.md`, and `CLAUDE.md` first.

I want to rebalance the underpowered bloodline traits in `FCL1_bloodlines/common/traits/00_bloodlines.txt` (`blood_of_tuscia_secondary`, `blood_of_greater_iberia_secondary`, `blood_of_armenia_secondary`, and `blood_of_the_winner`, plus any other minor outlier you spot among the 11 regional secondary traits — excluding `blood_of_muhammad*`).

1. Inspect `00_bloodlines.txt` and its localization files, then propose a balanced parity table with CK3 1.19-verified modifier keys.
2. Wait for my approval on the exact stats, then apply the edits, check braces/encoding/UTF-8 BOM, and update `FCL1_bloodlines/CHANGELOG.md`.
```
