# Handover — Retroactive Imperator: Rome Stream & Save Analysis (Stellaris Memory Vault)

> **Status:** **Step 1 Complete (`2026-12-30`)** — All 20 Imperator: Rome YouTube streams (`PLE0XwIrpfpFg`) have been archived with searchable transcripts (`src/twitch-highlights/archive/`), compiled into an 18-clip *Best of Imperator: Rome* montage (`src/twitch-highlights/output/best_of_imperator_rome_fcl1.mp4`), distilled into `game-1-imperator-rome/STREAM_NOTES_AND_IDEAS.md` + `EVENTS.md`, and merged into `memory-vault/03`, `04`, and `06` with clickable YouTube timestamps.  
> **Remaining Optional Step 2:** Deep `.rome` save-by-save TypeScript diff (`treasure_manager` ancient relics & intermediate lost Great Wonders across all 20 snapshots in `game-1-imperator-rome/save-games/`).  
> **Goal:** Deep-mine **all Imperator: Rome streams and save files** so Era 1 (`304 BC → ~890 AD`) gets the same hilarious voice quotes, clip timestamps, rivalries, and hidden wonders in `game-7-stellaris/memory-vault/` as CK3 already has.

---

## 1. Existing Source Material in Repo

- **Imperator: Rome Session Log:** `campaign-2026-07-12-the-first/game-1-imperator-rome/EVENTS.md`
- **Imperator: Rome Save Archive:** `campaign-2026-07-12-the-first/game-1-imperator-rome/save-games/` (multiple session snapshots through final `1229-EDITED-1.rome`)
- **Imperator Parser (TypeScript):** `src/imperator-rome-parser/`
- **Twitch Highlights Pipeline:** `src/twitch-highlights/` (`detect_highlights.py`, `cut_clips.py`, `merge_session_context.py`)
- **Bloodline Lore Already Extracted:** `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/localization/english/bloodlines_l_english.yml`
- **Target Vault:** `campaign-2026-07-12-the-first/game-7-stellaris/memory-vault/` (`01`–`06`)

---

## 2. What Was Already Seeded vs. What Is Still Missing

### Already Seeded (from `EVENTS.md` + 5 `.rome` saves)
- Major AI titans: **Ptolemies** (`616` terr), **Carthage** (`249` terr), **Maurya** (`395` terr), **Seleukids** (`325` terr), and late-antiquity **Cypriot Crisis Empires** (`Lapethos` `445` terr).
- Key player Great Wonders from `1229-EDITED-1.rome`: *Haters Of Tuscia*, *Big Powerful Ben*, *Conquerers of Armorica*, *Tomb of Sveshtari*, *Twin Spires of Borysthenia*, *Tenare Beacons*, *Karidus / Argant Mega-Complex*, *Colossus of Rhodes*.
- Basic `EVENTS.md` moments: Erased Rome, First Antique War, Wrong Ambassador (Carthage/Mauretania), Secret Pact of Rhodes & Ethiopia, Albion's decolonization meme, Scythia's "some grandma" civil war, Israel's "eternal friendship."

### Missing (High-Value Retroactive Targets)
1. **Verbatim Ukrainian Voice Quotes & VOD Timestamps (`06-quotes-memes.md`):**
   - Run Imperator VODs through `twitch-highlights` (audio spikes + AI audio curation / `faster-whisper` transcripts).
   - Pull the exact voice reactions behind the biggest Imperator moments: wiping out Rome, the First Antique War, the Carthage ambassador mix-up, selling the Phoenician port for 7 gifts, Scythia's "якусь бабку" civil war, the Ethiopian war fought in the English Channel, and naming Great Wonders like *"Haters Of Tuscia"*.
2. **Full Save-by-Save Timeline Diff (all `.rome` snapshots in `save-games/`):**
   - Extract **exact dates, ruler names, major wars, battle casualties, and Great Wonder build dates** across every intermediate `.rome` save (not just the 5 sampled earlier).
   - Check for **missing player-built Great Wonders** (especially for Tuscia, Macedonia, Belgia, Germania, Numidia/Mauretania, Armenia, and Israel — some may have been destroyed or renamed before `1229-EDITED-1.rome`!).
   - Mine **Imperator sacred treasures / relics** (`treasure_manager` in `.rome` saves!) held in player holy sites at the end of Imperator so ancient relics from 300 BC can bridge straight into `02-relics-artifacts.md`!
3. **Player Heritage Enrichment (`01-player-heritage.md`):**
   - Fill in exact dynasty names, peak pop counts, iconic rulers, and ethic-drift milestones for all 10 players across the full Imperator arc.

---

## 3. Suggested Execution Workflow for That Session

1. **Tooling note:** Prefer **Node.js / TypeScript** for any new Imperator save-mining scripts (building on `src/imperator-rome-parser/` if helpful) since the user is a Node.js developer.
2. **Step 1 — Process Imperator VODs:** Run `detect_highlights.py` + AI audio curation on the Imperator VODs, saving curated manifests (`vod_<id>_curated.json`) with exact `?t=HHhMMmSSs` links.
3. **Step 2 — Mine `.rome` Save Archive:** Extract `treasure_manager` relics, intermediate Great Wonders (including any lost before 1229 AUC), war history, and standout ruler dynasties across all saves in `game-1-imperator-rome/save-games/`.
4. **Step 3 — Merge Into Memory Vault:**
   - Keep entries bilingual: **English descriptions + verbatim Ukrainian stream quotes inline**.
   - Update `01-player-heritage.md`, `02-relics-artifacts.md` (with `ir_relic_*`), `03-dig-sites-anomalies.md` (`ir_site_*` / `ir_anom_*`), `04-wonders-megastructures.md`, `05-fallen-and-marauders.md`, and `06-quotes-memes.md` (`ir_q*` with VOD links).
   - Cap new additions to truly iconic highlights (~10–15 best Imperator quotes/clips, ~3–5 ancient treasures, ~2–4 new dig sites) to keep the final Stellaris mod tight and focused.
