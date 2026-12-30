---
name: ck3-session-reporting
description: Parse and diff CK3 multiplayer saves, detect and cut Twitch VOD highlights, update game-2-ck3/EVENTS.md, and draft weekly Ukrainian Discord posts for #хроніки-мегакампанії-1.
---

# CK3 session reporting, Twitch highlights & Discord chronicles

Use when the user asks to summarize a CK3 session, diff `.ck3` saves, update `EVENTS.md`, find/cut Twitch VOD highlight clips, or draft weekly Discord chronicles/nominations/polls.

## Key files & tools

- Saves: `campaign-2026-07-12-the-first/game-2-ck3/save-games/*.ck3`
- Session log: `campaign-2026-07-12-the-first/game-2-ck3/EVENTS.md`
- CK3 save parser: `src/ck3-parser/parse_ck3.py` (outputs archived per session in `src/ck3-parser/output/YYYY-MM-DD/`)
- Twitch/video toolkit: `src/twitch-highlights/` (`archive_youtube.py`, `search_archive.py`, `build_compilation.py`, `fetch_twitch_markers.py`, `detect_highlights.py`, `cut_clips.py`, `merge_session_context.py`)
- Session clips folder naming convention: `src/twitch-highlights/output/clips_YYYY-MM-DD_sNN_<game>_<source>` (e.g. `clips_2026-12-26_s24_ck3_tw-2969149721` or `clips_2026-09-12_s11_ir_yt-RvvHnFmSms0`), auto-resolved by `cut_clips.py --output-root src\twitch-highlights\output` from `"session"` metadata in `highlights.json`.
- Discord playbook & templates: `campaign-2026-07-12-the-first/game-2-ck3/discord/WEEKLY_PLAYBOOK.md`, `TEMPLATES.md`
- Stellaris Memory Vault: `campaign-2026-07-12-the-first/game-7-stellaris/memory-vault/` (`INBOX.md` + `01`–`06` lore ledgers)
- Discord target channels on FCL: `#хроніки-мегакампанії-1` (chronicles, maps, nominations, public Rule 1.6 ultimatums & IC letters) + forum thread `глобальні-кампанії` → `Мегакампанія #1: Середньовіччя` (OOC chat, save files, memes, Thu/Fri polls) + `Команда тестування моду...` (mod/balance feedback) + `Diplomacy 1x1` voice.

## Workflow

### 1. Parse & diff CK3 saves (always start here for factual grounding)

Find the two newest `.ck3` saves in `campaign-2026-07-12-the-first/game-2-ck3/save-games/` (or use the paths the user provides) and run:

```powershell
python src\ck3-parser\parse_ck3.py <prev.ck3> <curr.ck3> --out-dir src\ck3-parser\output\YYYY-MM-DD --vault-candidates
```

- Always write to a dated subfolder (`--out-dir src\ck3-parser\output\YYYY-MM-DD`) so previous session snapshots stay archived in git instead of being overwritten.
- `--vault-candidates` extracts player famed/illustrious/stolen artifacts, newly built special buildings, bloodline carrier counts/crossovers, nicknames/bizarre deaths, legends, and top AI threats into `session_diff.json`, `session_report.md`, and `vault_candidates.md`.
- Single-save inspection: `python src\ck3-parser\parse_ck3.py <curr.ck3> --out-dir src\ck3-parser\output\YYYY-MM-DD --vault-candidates`
- Optional flags: `--include-inactive` (include absent/dropped players), `--include-medium-memories` (include marriages, firstborns, rivalries, allied wars), `--loc-dir <path>` (mod `*_l_english.yml` localization is auto-discovered relative to the save).
- Read `src/ck3-parser/output/YYYY-MM-DD/session_report.md` and `session_diff.json`. Verify there are no unresolved numeric IDs.

### 2. Optional: YouTube transcript archive, Twitch highlights & clip cutting

- **Sync permanent YouTube transcript archive first (incremental, ~10s once the stream is uploaded to playlist `PLE0XwIrpfpFg`):**
  ```powershell
  python src\twitch-highlights\archive_youtube.py --playlist "https://www.youtube.com/playlist?list=PLE0XwIrpfpFg"
  ```
  - This stores searchable `.json` + `.txt` transcripts under `src/twitch-highlights/archive/transcripts/` and updates `archive/INDEX.md`.
  - Search across all archived sessions anytime with `python src\twitch-highlights\search_archive.py "<query>" --game ck3 --context 2` (outputs permanent clickable YouTube `&t=...s` links).
  - Pass the archived `.json` transcript directly to `detect_highlights.py --transcript` and `merge_session_context.py --transcript` — and **prefer permanent YouTube `&t=...s` links over expiring Twitch VOD links** in `EVENTS.md` and `memory-vault/`.

Run audio/video cutting when the user provides a Twitch VOD or YouTube URL, local video/audio file, Twitch markers, chat JSON (`TwitchDownloaderCLI`), or transcript:

- **FFmpeg path:** If system `ffmpeg` is not on `PATH`, check Python's bundled `imageio_ffmpeg` (`python -c "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"`) and pass it via `--ffmpeg <path>` and `yt-dlp --ffmpeg-location <path>`.
- **Fast 2-step Twitch VOD workflow (avoids downloading ~10 GB `1080p60` VODs):**
  1. Download **audio only** into a temp/scratch folder:
     ```powershell
     python -m yt_dlp -f Audio_Only -N 8 --ffmpeg-location <ffmpeg> -o <scratch>\vod_audio.mp4 <TWITCH_VOD_URL>
     ```
  2. Scan audio spikes (note: OBS compressors flatten extreme peaks, so `--audio-z 1.7 --audio-min-db -32` works much better than `2.5` on compressed Discord voice streams!):
     ```powershell
     python src\twitch-highlights\detect_highlights.py --media <scratch>\vod_audio.mp4 --ffmpeg <ffmpeg> --audio-z 1.7 --audio-min-db -32 --markers <markers.json> --chat <chat.json> --transcript <vod.srt> --output src\twitch-highlights\output\highlights.json --export-prompt src\twitch-highlights\output\score_prompt.md --top 10
     ```
  3. **AI curation (recommended):** Slice 30–70s `.mp3` previews of the top 5–8 spikes into scratch, inspect them with `read_file` audio support to filter false positives (rehosts, silence, mic bumps), refine start/end timestamps, and write clean Ukrainian titles & reasons into `curated_highlights.json`.
  4. Download **only the selected segments** from `1080p60` via `yt-dlp --download-sections "*HH:MM:SS-HH:MM:SS"` (takes ~20s instead of 20 min!), then encode Discord-ready `<9.5 MB` clips with `cut_clips.py`:
     ```powershell
     python src\twitch-highlights\cut_clips.py --highlights <manifest.json> --video <video.mp4> --preset discord --discord-passes 1 --max-mb 9.2 --ffmpeg <ffmpeg> --output-dir src\twitch-highlights\output\clips
     ```
     - Preview planned cuts safely anytime with `--dry-run`.
  5. Optional: fetch Twitch Stream Markers (`TWITCH_CLIENT_ID` + `TWITCH_ACCESS_TOKEN`):
     ```powershell
     python src\twitch-highlights\fetch_twitch_markers.py --video-id <VOD_ID> --output markers.json
     ```
  6. **Merge CK3 save-diff + Twitch context into one bundle**:
     ```powershell
     python src\twitch-highlights\merge_session_context.py --save-diff src\ck3-parser\output\YYYY-MM-DD\session_diff.json --highlights src\twitch-highlights\output\curated_highlights.json --markers <markers.json> --transcript <vod.srt> --output src\twitch-highlights\output\session_bundle.md
     ```

### 3. Update `EVENTS.md` (when requested)

- Prepend the new `## звіт за YYYY-MM-DD` section at the top of `campaign-2026-07-12-the-first/game-2-ck3/EVENTS.md` (newest first).
- Keep the repo's Ukrainian format: `### Гравці`, `### Ledger` (table with deltas from `session_report.md`), and concise `### Помічені події`.
- Preserve any manual player notes/context the user already wrote — enrich them with verified save facts rather than overwriting them.

### 4. Draft Discord posts for `#хроніки-мегакампанії-1`

- Follow `campaign-2026-07-12-the-first/game-2-ck3/discord/TEMPLATES.md` and `WEEKLY_PLAYBOOK.md` (3 drops: Map+Ledger → Chronicle+Emoji Nominations → Thu/Fri «Ставки тижня» Polls).
- Write to `campaign-2026-07-12-the-first/game-2-ck3/discord/ISSUE_YYYY-MM-DD_DRAFT.md` (or reply directly if the user only asked for chat text).
- **Discord formatting rules:**
  - Do NOT use Markdown pipe tables (`| a | b |`) inside copy-paste Discord blocks — Discord does not render them. Use emoji bullet cards or narrow (`<=46` char) fenced `text` codeblocks.
  - Do NOT tag/ping players with `@` in Discord posts (write plain player names without `@`, e.g. `FrankoUA` instead of `@FrankoUA`, so members aren't notified).
  - Keep native Discord Poll options under 55 characters.
  - Reference `#хроніки-мегакампанії-1` as the single chronicle channel.

### 5. Update Stellaris Memory Vault (2–3 highlights max per session)

- Review `vault_candidates.md` (from `parse_ck3.py --vault-candidates`), Block #3 of `session_bundle.md` (from `merge_session_context.py`), and any standout stream quotes from `src/twitch-highlights/archive/`.
- Append **at most 2–3 standout items** (1–2 verbatim Ukrainian stream quotes with **permanent YouTube `&t=...s` links** + 1 notable artifact, special building, war, or AI boss) into `campaign-2026-07-12-the-first/game-7-stellaris/memory-vault/` (`INBOX.md` or directly into `01`–`06`), keeping descriptions in English and verbatim stream quotes in Ukrainian.

## Guardrails

- **No fabrication:** Every ruler name, nickname, house, faith, title, troop count, and in-game date must come directly from `session_diff.json` / `session_report.md` or user-provided notes.
- **No mod changelog needed:** Per `CLAUDE.md`, skip mod `CHANGELOG.md` edits when only updating `EVENTS.md`, `discord/`, `src/`, or `.agents/skills/`.
- **Do not touch `campaign-2026-07-12-the-first/game-2-ck3/mod/`** during reporting tasks.
