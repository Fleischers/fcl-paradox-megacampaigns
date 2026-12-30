# Twitch & Video Highlights Pipeline для CK3 Мегакампанії

Модульний пайплайн на **Python 3 (тільки стандартна бібліотека + `ffmpeg`)** для двох головних задач після щотижневої мультиплеєрної сесії CK3:

1. **Автоматичний пошук і нарізка найкращих кліпів** з 3–5-годинних Twitch VOD (включно з готовим пресетом для **Discord < 9.5 MB**).
2. **Легке логування сесії** — об'єднання фактів із CK3 save-diff + Twitch Stream Markers + хайлайтів + цитат транскрипту в один готовий промпт (`session_bundle.md`), з якого AI за один прохід генерує і `EVENTS.md`, і живу Хроніку для Discord.

---

## Склад модулів

| Файл | Призначення |
| --- | --- |
| `archive_youtube.py` | Індексація YouTube-плейлистів мегакампанії: метадані + дедупліковані українські субтитри (`.json` + `.txt`) + `archive/INDEX.md`. |
| `search_archive.py` | Миттєвий пошук по всьому транскрипт-архіву з фільтрами (`--game`, `--session`, `--date`, `--regex`) і клікабельними YouTube `?t=...s` посиланнями. |
| `build_compilation.py` | Монтаж мульти-сесійних компіляцій (*Best of Imperator / CK3*) із нормалізацією гучності (`loudnorm`), фейдами та YouTube-главами (`_chapters.txt`). |
| `detect_highlights.py` | Мультисигнальний детектор хайлайтів: звук (сміх/крики у Discord) + Stream Markers + сплески чату Twitch + ключові слова транскрипту -> `highlights.json` і `score_prompt.md`. |
| `fetch_twitch_markers.py` | Завантаження Stream Markers і списку останніх VOD через Twitch Helix API (`TWITCH_CLIENT_ID` + `TWITCH_ACCESS_TOKEN`). |
| `cut_clips.py` | Нарізка топ-N кліпів через `ffmpeg` у двох пресетах: `discord` (720p, < 9.5 MB) та `hq`. Підтримує авто-іменування папок сесій (`clips_YYYY-MM-DD_sNN_<game>_<source>`) і `--dry-run`. |
| `merge_session_context.py` | Об'єднує CK3 save-diff JSON + `highlights.json` + маркери + транскрипт у `session_bundle.md` для генерації `EVENTS.md` і Discord-хроніки. |
| `common.py` | Спільні утиліти: парсинг таймкодів, маркерів, субтитрів (`.srt`/`.vtt`/Whisper `.json` із дедуплікацією YouTube VTT), транслітерація та канонічне іменування сесій. |
| `test_pipeline.py` | Автоматичні тести всіх етапів (без потреби в реальному VOD або `ffmpeg`). |

---

## Система іменування папок і файлів сесій

Щоб кожна папка кліпів одразу сортувалася хронологічно та прив'язувалась до реальної дати, номера вечора, гри та відео на YouTube/Twitch, використовується єдиний формат:

```text
clips_YYYY-MM-DD_sNN_<game>_<source>
```

Приклади:
- `clips_2026-07-19_s02_ir_yt-IbZeiJbS3g8` — Imperator: Rome, вечір #2, YouTube `IbZeiJbS3g8`
- `clips_2026-09-12_s11_ir_yt-RvvHnFmSms0` — Imperator: Rome, вечір #11, YouTube `RvvHnFmSms0`
- `clips_2026-12-20_s23_ck3_tw-2963833888` — CK3, вечір #23, Twitch VOD `2963833888`
- `clips_2026-12-26_s24_ck3_tw-2969149721` — CK3, вечір #24, Twitch VOD `2969149721`

`detect_highlights.py` зберігає блок `"session"` у маніфесті (за прапорцями `--session-date`, `--session-num`, `--game`, `--vod-url`, `--title`), а `cut_clips.py` автоматично підхоплює його через `--output-root src\twitch-highlights\output`.

---

## Архів транскриптів YouTube та компіляції (*Best of*)

```powershell
# 1. Зібрати/оновити архів субтитрів із YouTube-плейлиста (інкрементально):
python src\twitch-highlights\archive_youtube.py --playlist "https://www.youtube.com/playlist?list=PLE0XwIrpfpFg"

# 2. Пошук по всьому архіву (результати одразу з YouTube ?t=...s):
python src\twitch-highlights\search_archive.py "карфаген" --game ir --context 2
python src\twitch-highlights\search_archive.py "зрада|розсинхрон|кліпніть" --regex

# 3. Зібрати компіляцію з кураторського JSON-маніфесту:
python src\twitch-highlights\build_compilation.py --manifest best_of_imperator.json --output output\best_of_imperator.mp4 --ffmpeg <ffmpeg>
```

---

## Що вже встановлено на цьому ПК vs що потрібно доставити

За результатами перевірки середовища Windows:

- **Вже готово:**
  - `python` (Python 3.11.3) та `pip` — усі скрипти цього пайплайну працюють без сторонніх pip-пакетів.
  - `winget` та `choco` — готові для встановлення CLI-утиліт в 1 команду.
- **Потрібно встановити для роботи з реальними VOD:**
  - `ffmpeg` — обов'язковий для аналізу звуку у `.mp4`/`.mkv`/`.m4a` та нарізки кліпів (`cut_clips.py`).
  - `yt-dlp` — завантаження VOD (відео або лише аудіо) з Twitch.
  - `TwitchDownloaderCLI` — завантаження чату VOD у форматі JSON (`comments`).
  - *(Опційно)* `faster-whisper` — локальна транскрипція української мови у `.srt` / `.json`.

Швидке встановлення у PowerShell:

```powershell
# 1. Обов'язкові CLI-інструменти (ffmpeg + yt-dlp)
winget install --id Gyan.FFmpeg -e
winget install --id yt-dlp.yt-dlp -e

# 2. Завантаження чату Twitch VOD
winget install --id lay295.TwitchDownloaderCLI -e

# 3. Опційно: локальна транскрипція мовлення (Whisper)
pip install faster-whisper
```

> Після встановлення `winget`-пакетів перезапустіть термінал PowerShell, щоб оновився `PATH`.

---

## Крок 0. 1-клік Stream Markers під час стріму (найкращий сигнал!)

Сплески звуку й чату знаходять сміх автоматично, але **Stream Markers** — це 100% точний сигнал сюжетних моментів (зрада васала, падіння халіфату, кумедний баг).

### Варіант A — Через OBS Studio (найзручніше, 1 клік)
1. Підключіть свій Twitch-акаунт в **OBS -> Settings -> Stream -> Connect Account**.
2. У меню **Docks** увімкніть **Twitch Quick Actions** (Швидкі дії) — там є кнопка **Add Stream Marker** (можна додати короткий підпис або тиснути без тексту).
3. Для гарячої клавіші (1 кнопка на клавіатурі або Stream Deck):
   - У **Elgato Stream Deck** є вбудована дія `Twitch -> Create Stream Marker`.
   - Без Stream Deck можна поставити безкоштовний **Streamer.bot** або **SAMMI**, прив'язати хоткей (наприклад `F9`) до дії `Twitch -> Create Stream Marker`.

### Варіант B — Через чат Twitch (для стрімера і модераторів)
Просто напишіть у чат (або дайте право модераторам / редакторам каналу):
```text
/marker Васал зрадив під час Хрестового походу
```

### Варіант C — Простий текстовий файл нотаток (якщо стрімите не ви)
Створіть `markers.txt` у форматі `HH:MM:SS Опис`:
```text
00:42:15 Васал оголосив війну просто під час облоги
01:18:40 Халіфат розвалився від авантюриста
02:55:10 Смішний десинхрон і паніка в Discord
```

---

## Крок 1. Завантаження VOD, чату та маркерів

Знайдіть ID вашого VOD з посилання `https://www.twitch.tv/videos/2345678901` (тут ID = `2345678901`).

### 1.1. Завантаження VOD (`yt-dlp`)
```powershell
# Повне відео (1080p/720p) для подальшої нарізки кліпів:
yt-dlp -f "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best" -o "vod_session.mp4" "https://www.twitch.tv/videos/2345678901"

# АБО надшвидкий варіант лише аудіо (для пошуку хайлайтів і транскрипції без качання 10 ГБ):
yt-dlp -x --audio-format m4a -o "vod_audio.m4a" "https://www.twitch.tv/videos/2345678901"
```

### 1.2. Завантаження чату VOD (`TwitchDownloaderCLI`)
```powershell
TwitchDownloaderCLI chatdownload --id 2345678901 -o chat.json
```

### 1.3. Завантаження Stream Markers через Twitch Helix API
Потрібні змінні середовища `TWITCH_CLIENT_ID` та `TWITCH_ACCESS_TOKEN` (User Access Token зі scope `user:read:broadcast`):
```powershell
$env:TWITCH_CLIENT_ID = "ваш_client_id"
$env:TWITCH_ACCESS_TOKEN = "ваш_user_access_token"

# Подивитись ID останніх стрімів каналу:
python src\twitch-highlights\fetch_twitch_markers.py --channel ваш_нік --list-vods

# Завантажити маркери конкретного VOD:
python src\twitch-highlights\fetch_twitch_markers.py --video-id 2345678901 --output markers.json
```

---

## Крок 2 (Опційно). Транскрипція українською (`faster-whisper`)

Якщо додати субтитри `.srt`, детектор не лише підсилюватиме моменти зі словами на кшталт `війна`, `зрада`, `халіфат`, `авантюрист`, `смерть`, `хрестовий`, `кліпніть`, а й прикріпить **живі цитати** до кожного хайлайту та до хроніки!

```powershell
python -c "from faster_whisper import WhisperModel; m = WhisperModel('medium', compute_type='int8'); segs, _ = m.transcribe('vod_audio.m4a', language='uk'); import json; open('transcript.json','w',encoding='utf-8').write(json.dumps({'segments':[{'start':s.start,'end':s.end,'text':s.text.strip()} for s in segs]}, ensure_ascii=False, indent=2))"
```

---

## Крок 3. Автоматичний пошук хайлайтів (`detect_highlights.py`)

Можна передавати будь-яку комбінацію з 4 сигналів (`--media`, `--markers`, `--chat`, `--transcript`):

```powershell
python src\twitch-highlights\detect_highlights.py `
  --media vod_session.mp4 `
  --markers markers.json `
  --chat chat.json `
  --transcript transcript.json `
  --pre 20 --post 15 --max-duration 75 `
  --output highlights.json `
  --export-prompt score_prompt.md
```

Корисні прапорці:
- `--pre 20 --post 15` — запас секунд до та після піку (налаштовується).
- `--audio-z 2.5` — поріг сплеску гучності (зменште до `2.0`, якщо хочете більше кандидатів, або підніміть до `3.0` для лише найгучніших криків/сміху).
- `--chat-z 2.2 --chat-min-msgs 4` — чутливість до сплесків чату та емоутів (`KEKW`, `LUL`, `OMEGALUL`, `???`, `ахах`, `зрада`).
- `--keywords-file custom_keywords.txt` — додати власні меми/імена гравців вашої кампанії (формат: `слово: 2.0`).

---

## Крок 4. AI-відбір найкращих кліпів

Прапорець `--export-prompt score_prompt.md` створює компактний Markdown-файл із топ-кандидатами, сигналами, чатом та цитатами.

1. Скиньте `score_prompt.md` у чат AI-агента (Antigravity / Gemini).
2. AI вибере **5–8 найсмішніших/найдраматичніших кліпів**, вигадає влучні назви й поверне JSON у форматі `highlights_curated.json`, який напряму приймає `cut_clips.py`!

---

## Крок 5. Автонарізка кліпів (`cut_clips.py`)

### Пресет `discord` (720p, H.264/AAC, < 9.5 MB для безкоштовного Discord)
Скрипт автоматично розраховує бітрейт відео й аудіо під тривалість кожного кліпу та кодує у 2 проходи (`--discord-passes 2`), щоб гарантовано вкластись у ліміт Discord 10 MB:

```powershell
# Спочатку перевірити команди без кодування (--dry-run):
python src\twitch-highlights\cut_clips.py --video vod_session.mp4 --highlights highlights.json --preset discord --top 5 --dry-run

# Нарізати топ-5 кліпів для Discord:
python src\twitch-highlights\cut_clips.py --video vod_session.mp4 --highlights highlights.json --preset discord --top 5 --output-dir clips_discord

# Вирізати конкретні номери (наприклад #1, #3, #7) швидким 1-pass:
python src\twitch-highlights\cut_clips.py --video vod_session.mp4 --highlights highlights.json --preset discord --indices 1,3,7 --discord-passes 1
```

### Пресет `hq` (для YouTube / Twitch / архіву)
```powershell
# Миттєва нарізка без перекодування (-c copy):
python src\twitch-highlights\cut_clips.py --video vod_session.mp4 --highlights highlights.json --preset hq --hq-mode copy --top 5 --output-dir clips_hq

# Покадрово точне перекодування високої якості (CRF 18):
python src\twitch-highlights\cut_clips.py --video vod_session.mp4 --highlights highlights.json --preset hq --hq-mode reencode --top 5 --output-dir clips_hq
```

---

## Крок 6. Генерація `EVENTS.md` + Хроніки для Discord (`merge_session_context.py`)

Об'єднайте JSON-диф сейву CK3 (`session_date`, `players`, `events`) з хайлайтами, маркерами та транскриптом:

```powershell
python src\twitch-highlights\merge_session_context.py `
  --save-diff ck3_save_diff.json `
  --highlights highlights.json `
  --markers markers.json `
  --transcript transcript.json `
  --output session_bundle.md
```

Отриманий файл `session_bundle.md` містить структуровані факти гри, таблицю гравців, топ-моменти зі стріму, цитати та готову інструкцію — достатньо передати його AI-агенту або Gemini, щоб за один запит отримати готовий блок для `EVENTS.md` і дотепну Хроніку для Discord.

---

## Перевірка працездатності (автотести)

Запустіть вбудовані юніт-тести (працюють повністю автономно, без `ffmpeg` і без відеофайлів):

```powershell
python src\twitch-highlights\test_pipeline.py
```
