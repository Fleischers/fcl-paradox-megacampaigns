# CK3 Multiplayer Save Parser (`ck3-parser`)

Швидкий CLI-інструмент на чистому Python 3 (тільки стандартна бібліотека, без зовнішніх залежностей) для аналізу мультиплеєрних сейвів **Crusader Kings III** (`.ck3`) та генерації звітів між ігровими сесіями.

Fast, zero-dependency Python 3 CLI tool for inspecting CK3 multiplayer saves and generating session-to-session diffs (`session_diff.json` + Ukrainian `session_report.md`).

## Можливості / Features

- **Швидкий таргетований парсинг:** читає 150–250 МБ `gamestate` із ZIP-архіву `.ck3` за ~1–3 секунди.
- **Повний профіль кожного гравця:** правитель, прізвисько, вік, дім/династія, віра, культура, основний титул або табір авантюриста, політичний статус (незалежний / васал / данник кочовиків / авантюрист).
- **Метрики та дельти (`+/-`):** розмір держави (всі графства з васалами), домен, середній розвиток (development) держави та домену, золото, дохід, престиж, благочестя, страх, живі члени династії, війни (наступальні/оборонні + W/L за сесію), а також метрики авантюристів (рівень табору, провізія, виконані контракти, пройдені провінції).
- **Хронологія сесії:** зміни правителів і перемикання персонажів (`legacy`), фільтровані ключові спогади (`character_memory_manager`) з іменами учасників, та значущі зміни титулів (`landed_titles` history) у вікні `prev_date → curr_date`.
- **Автопошук локалізації модифікацій:** автоматично підхоплює `../mod/*/localization/**/_l_english.yml` поруч із папкою `save-games/` (тільки читання) для коректних назв династій і титулів із конвертера Imperator: Rome → CK3.

## Використання / Usage

Потрібен Python 3.9+ (жодних `pip install`).

### 1. Порівняння двох сесій (Session Diff)

```powershell
python src\ck3-parser\parse_ck3.py `
  campaign-2026-07-12-the-first\game-2-ck3\save-games\FCL1-2026-12-20-Lugo.ck3 `
  campaign-2026-07-12-the-first\game-2-ck3\save-games\Andrii-FCL1-2026-12_26.ck3 `
  --out-dir src\ck3-parser\output\2026-12-26
```

Рекомендується завжди вказувати `--out-dir src\ck3-parser\output\YYYY-MM-DD`, щоб зберігати окремий архів для кожної сесії без перезапису попередніх звітів:
- `session_diff.json` — структуровані дані для подальшої автоматизації (Twitch/Discord боти, графіки).
- `session_report.md` — готовий Markdown-блок українською для вставки в `EVENTS.md`.

### 2. Інспекція одного сейву (Single Save)

```powershell
python src\ck3-parser\parse_ck3.py `
  campaign-2026-07-12-the-first\game-2-ck3\save-games\Andrii-FCL1-2026-12_26.ck3 `
  --out-dir src\ck3-parser\output\2026-12-26
```

Створює `save_summary.json` та `save_report.md`.

### Додаткові параметри / Options

| Прапорець | Опис |
| :--- | :--- |
| `--out-dir DIR` | Папка для вихідних файлів (за замовчуванням `src/ck3-parser/output`) |
| `--loc-dir DIR` | Додаткова папка локалізації CK3 (можна передати кілька разів) |
| `--include-inactive` | Включити гравців, які вибули до початку сесії |
| `--include-medium-memories` | Додати до хронології події середньої важливості (шлюби, первістки, суперництва, союзні війни) |
