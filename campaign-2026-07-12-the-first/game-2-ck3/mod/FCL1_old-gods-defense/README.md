# FCL1 Old Gods Defense League

Standalone CK3 1.19 companion submod for `FCL1 core export` and `FCL1 Bloodlines`. Gives Imperator: Rome ancient faiths, Rabbinism, and their player-reformed/custom descendant faiths a fair, mid-campaign save-compatible defensive counter-mechanic when targeted by a Catholic Crusade or Islamic Jihad (`undirected_great_holy_war` or `directed_great_holy_war`).

## Installation

After merging into the repository, copy `FCL1_old-gods-defense.mod` into your local Paradox Launcher mod directory:

```text
%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\FCL1_old-gods-defense.mod
```

Then enable **FCL1 Old Gods Defense League** in your launcher playset after **FCL1 core export** and **FCL1 Bloodlines**.

## Features

- **Call the Defenders of the Ancient Faith** (`fcl1_call_defenders_ancient_faith_decision`):
  - Available once per Great Holy War to any landed primary defender practicing an explicit Imperator/ancient religion (including player-reformed/custom descendant faiths, excluding Catholicism, Orthodoxy, Ash'ari, and unrelated global `rf_pagan` religions).
  - Costs `250` Piety (waived if Piety is below `250`).
  - Spawns a war-bound (`war = scope:ghw_war`, `inheritable = no`) defensive host sized to ~30% of the attacking coalition's current military strength surplus:
    - Human defenders: clamped to `[3000, 15000]` levies + 6–15 Men-at-Arms stacks (`armored_footmen`, `pikemen_unit`, `bowmen`).
    - AI defenders: toned-down 50% version, clamped to `[2000, 7500]` levies + 3–7 Men-at-Arms stacks.
- **Pact of the Old Gods** (`fcl1_ogd.0001`):
  - Sent within 1–5 days to independent landed rulers (`county+` for players, `duchy+` for AI) within diplomatic range who practice an eligible ancient/Imperator religion or carry an Imperator Bloodline trait (excluding the attacker's faith, active war participants, attacker allies, rulers allied in war to any war attacker, and rulers at war with any war defender).
  - Choices: **Join the Defense!** (`add_defender`, `+250` Piety, `+30` mutual opinion for 20 years), **Send Secret Subsidies** (`-200` Gold -> `+200` Gold to the current primary defender, `+15` defender opinion for 15 years), or **Stay Neutral** (no penalty; unrelated distant cross-faith AIs strongly prefer neutrality).
- **Bulwark of the Old Gods** (`fcl1_bulwark_of_the_old_gods_modifier`):
  - Granted for 20 years when an ancient/Imperator-faith primary defender wins a Great Holy War (`+1.0` monthly Piety, `+10` same-faith opinion, `+1.0` monthly Prestige), accompanied by chronicle events for the victor (`fcl1_ogd.0002`) and other players (`fcl1_ogd.0003`).

## Mid-Campaign Save Compatibility

- No `on_game_start` state is required. All triggers evaluate live wars (`any_character_war`), current faiths, and current bloodline traits, and per-war deduplication is stored directly on the war scope (`fcl1_ogd_defenders_called`).
- Safe to enable even while a Great Holy War is already active or being prepared.

## Verified Imperator & Ancient Religion IDs

Verified against `FCL1_core-export/common/religion/religion_types/IRtoCK3_all_religions.txt` (matching at the `religion = religion:*` level automatically covers all base faiths plus player-reformed and custom-created descendant faiths while avoiding unrelated global `rf_pagan` religions):

- **Hellenism (`hellenism_religion`)**: `hellenic_pagan` (also used by Tuscia / Italic — no separate `italic_pagan` ID exists in the export), `eleusinian_mysteries`, `mithraic_mysteries`
- **Canaanite (`canaanite_religion`)**: `canaanite_pagan`
- **Judaism (`judaism_religion`)**: `rabbinism`, `karaism`, `haymanot`, `malabarism`, `samaritan`, `kabarism`, `merkabah`
- **Celtic (`celtic_religion`)**: `briton_paganism`, `celtic_pagan`, `gallic_celtic`, `gaelic_paganism`, `celtiberian_paganism`
- **Paleo-Balkan (`paleo_balkan_religion`)**: `dacian_pagan`, `illyrian_pagan`
- **Iberic (`iberic_religion`)**: `iberian_pagan`
- **Scythian (`scythian_religion`)**: `scythian_pagan`
- **Germanic (`germanic_religion`)**: `germanic_pagan`, `norse_pagan`, `anglo_pagan`
- **Kushitism (`kushitism_religion`)**: `kushitism_pagan`, `egyptian_pagan`, `atenist_pagan`
- **North African (`north_african_religion`)**: `north_african_acham_pagan`, `berber_pagan`
- **Anatolian (`anatolian_religion`)**: `anatolian_pagan`
- **Armenian (`armenian_religion`)**: `armenian_pagan`
- **Arabic (`arabic_religion`)**: `arabic_pagan`
- **Mesopotamian (`mesopotamian_religion`)**: `mesopotamian_pagan`
- **Basque (`basque_religion`)**: `basque_pagan`
- **Caucasian (`caucasian_religion`)**: `caucasian_pagan`
- **Zoroastrianism (`zoroastrianism_religion`)**: `mazdayasna`, `zurvanism`, `gayomarthianism`, `khurmazta`, `mazdakism`, `khurramism`, `urartuism`, `afridunism`, `mithra_religion`

## In-Game Verification Checklist

1. Enable `FCL1 core export`, `FCL1 Bloodlines`, and `FCL1 Old Gods Defense League` on a mid-campaign save with an active Crusade or Jihad targeting an ancient/Imperator faith.
2. Confirm **Call the Defenders of the Ancient Faith** appears for the primary defender, deducts `250` Piety (or `0` when below `250`), spawns a war-bound army scaled to the attacking coalition surplus, and disappears after use for that war.
3. Confirm eligible independent rulers in diplomatic range receive **Pact of the Old Gods** within 1–5 days and that all three options resolve cleanly (joining adds the ruler to the war with mutual opinion and Piety; subsidies transfer 200 Gold with defender opinion; neutrality applies no penalty).
4. Confirm the spawned army disbands when the war ends and that winning the Great Holy War grants **Bulwark of the Old Gods** for 20 years and fires the chronicle events.
