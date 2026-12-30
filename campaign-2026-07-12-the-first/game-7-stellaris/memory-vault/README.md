# FCL1 Stellaris Memory Vault

A living, era-agnostic lore ledger for **Campaign #1 (`campaign-2026-07-12-the-first`)** spanning **Imperator: Rome → CK3 → EU4 → Vic2 → HOI4 → Stellaris**.

Its goal is simple: capture iconic moments, artifacts, wonders, AI nightmares, and stream quotes *while they are fresh*, so when we build the final Stellaris mod after HOI4, nothing legendary from 304 BC or 958 AD has been forgotten.

---

## Directory Layout

| File | Purpose | Stellaris Target |
| :--- | :--- | :--- |
| [`INBOX.md`](INBOX.md) | Fast post-session scratchpad (raw drops, triaged in ~2 min) | Triage queue |
| [`01-player-heritage.md`](01-player-heritage.md) | Longitudinal timeline & ethic drift per player across all 5 games | Heritage Modifiers / Civics / Origins |
| [`02-relics-artifacts.md`](02-relics-artifacts.md) | Physical heirlooms, crowns, weapons, books, absurd trophies | Relics & Empire Modifiers |
| [`03-dig-sites-anomalies.md`](03-dig-sites-anomalies.md) | Wars, collapses, betrayals, bizarre deaths, desync multiverse gags | Archaeological Sites & Anomalies |
| [`04-wonders-megastructures.md`](04-wonders-megastructures.md) | Imperator Great Wonders, CK3 holy sites, EU4/Vic2 monuments | Planetary Features & Ruined Megastructures |
| [`05-fallen-and-marauders.md`](05-fallen-and-marauders.md) | Historic AI bosses, steppe hordes, adventurer hosts, HOI4 remnants | Fallen Empires, Marauders, Enclaves, Lost Colonies |
| [`06-quotes-memes.md`](06-quotes-memes.md) | Discord voice quotes & permanent YouTube stream clips (`src/twitch-highlights/archive/`) | Flavor events, loading tips, ship/system names |

*(Parked handovers for dedicated sessions: [`../mod/HANDOVER-EVE-GATE.md`](../mod/HANDOVER-EVE-GATE.md), [`../HANDOVER-IMPERATOR-RETRO-VAULT.md`](../HANDOVER-IMPERATOR-RETRO-VAULT.md), and [`../HANDOVER-DISCORD-BOT.md`](../HANDOVER-DISCORD-BOT.md). Also see the Imperator stream digest [`../../game-1-imperator-rome/STREAM_NOTES_AND_IDEAS.md`](../../game-1-imperator-rome/STREAM_NOTES_AND_IDEAS.md) and [`../../../src/twitch-highlights/archive/INDEX.md`](../../../src/twitch-highlights/archive/INDEX.md).)*

---

## Conventions

### 1. Bilingual Localization Rule (English + Authentic Ukrainian Quotes)
- **Descriptive prose & mechanical text:** Written in **English** (consistent with CK3 `FCL1_bloodlines` and vanilla Stellaris UI, stored in `localisation/english/*_l_english.yml` as **UTF-8 with BOM**).
- **Direct stream / Discord quotes & iconic player names:** Kept verbatim in **Ukrainian** (e.g. `«Аббасид багнутий, гра не розраховувала, що таке може існувати»`, `Якусь`, `Це якийсь Iccius`), with optional brief English context so the authentic humor survives untouched.
- *(Pre-mod tech check: verify Ukrainian Cyrillic glyph coverage `є`, `і`, `ї`, `ґ` in Stellaris's active UI font during mod prototyping.)*

### 2. ID & Status Lifecycle
- **ID prefix by era:** `ir_*`, `ck3_*`, `eu4_*`, `vic2_*`, `hoi4_*`.
- **Status values:**
  - `draft` — Captured from a session, save, or stream; open for polishing.
  - `canon` — Approved for inclusion in the Stellaris mod.
  - `scripted` — Already implemented in the Stellaris mod files.

### 3. Open Engagement vs. Semi-Secret GM Twists
- The `memory-vault/` historical facts, relics, and quotes are **open/shared** so players (including those who missed sessions) stay hyped and invested.
- When designing actual Stellaris **mechanical twists, hidden dig-site endings, or surprise crises**, keep those marked with a `> **GM Twist (spoiler):**` callout or in a separate private GM scratch file (`GM_SECRETS.local.md`, gitignored if desired) so players still get genuine surprises in 2200!

### 4. Permanent Video Link Rule (YouTube Over Twitch)
- Twitch VODs expire after 14–60 days, while our raw YouTube playlist (`https://www.youtube.com/playlist?list=PLE0XwIrpfpFg`) is permanent and indexed in `src/twitch-highlights/archive/`.
- **Always prefer permanent YouTube `&t=<sec>s` links** from `src/twitch-highlights/archive/` (searchable via `search_archive.py`) over ephemeral Twitch VOD links once the session is uploaded to YouTube.

---

## Weekly Workflow (~3 Minutes Per Session)

1. **Sync YouTube transcript archive (incremental, ~10s once uploaded):**
   ```powershell
   python src\twitch-highlights\archive_youtube.py --playlist "https://www.youtube.com/playlist?list=PLE0XwIrpfpFg"
   ```
   - Search any past joke, war, or quote across all archived eras anytime:
     `python src\twitch-highlights\search_archive.py "деколонізація" --context 2`
2. **Parse saves with vault extraction:**
   ```powershell
   python src\ck3-parser\parse_ck3.py <prev.ck3> <curr.ck3> --out-dir src\ck3-parser\output\YYYY-MM-DD --vault-candidates
   ```
3. **Merge with stream highlights & archived transcript (`session_bundle.md`):**
   `src\twitch-highlights\merge_session_context.py` combines the CK3 `vault_candidates`, curated highlights (formatting both YouTube `&t=...s` and Twitch `?t=...` links cleanly), and the archived `.json` transcript, prompting for **Block #3: Stellaris Memory Vault candidates**.
4. **Curate 2–3 highlights max per session:** Copy the best 1–2 stream quotes/moments (with permanent YouTube links) + 1 artifact/wonder/event into `INBOX.md` or directly into `01`–`06`. *(Hard cap of ~3 entries/session keeps the final mod tight and buildable.)*
5. **Discord synergy (manual now, bot-ready later):**
   - Weekly Discord Emoji Nomination winners (`#хроніки-мегакампанії-1`) automatically qualify for the vault.
   - Future option: the Node.js FCL Discord bot (`HANDOVER-DISCORD-BOT.md`) can add `/vault`, `🌌` reaction capture, and `/quote <search>` querying `src/twitch-highlights/archive/`.
6. **Era Seal (once per game transition: CK3 → EU4 → Vic2 → HOI4):**
   Update each player's completed-era row in `01-player-heritage.md`, cut a *Best of Era* compilation (`build_compilation.py`), and promote the top ~5–8 dig sites, ~3–5 relics, ~2–3 wonders, and 1–2 Fallen Empire/Marauder candidates per era to `canon`.
