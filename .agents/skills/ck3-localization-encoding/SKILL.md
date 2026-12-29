---
name: ck3-localization-encoding
description: Prevent and diagnose missing CK3 localization (raw keys in-game) or lexer BOM warnings caused by stripped UTF-8 BOM headers, formatting issues, or Steam Workshop ugc_*.mod playset overrides.
---

# CK3 localization encoding & validation

## Why localization files break

CK3's `localization_reader.cpp` **silently drops** any `.yml` localization file that does not begin with a **UTF-8 BOM (`EF BB BF`)**. When a file is dropped, every key in that file renders as its raw identifier in-game (for example, `fcl1_zalmoxiani_convert_dacian_getian_counties_decision` instead of `"Integrate Dacian and Getian Lands"`), with no obvious crash.

**Root cause in this repo:** Standard file-editing tools (`edit_file`, `write_file`, and many text editors) write plain UTF-8 without a BOM, stripping `EF BB BF` whenever a `.yml` file is edited or created. (For example, commit `af87e04` stripped the BOM on `fcl1_custom_cultures_l_english.yml`, which had to be restored in `dfde0f0`.)

Other causes of broken `.yml` files:
- Missing or mismatched language header on line 1 (must be `l_english:` for `*_l_english.yml`).
- Missing leading space before keys (each entry must be indented by at least one ASCII space, e.g. ` key: "value"` or ` key:0 "value"`).
- Non-breaking spaces (`\u00a0`) used as indentation instead of ASCII spaces (`0x20`).
- Unescaped `"` inside a localized string.

## Mandatory check after editing `.yml` files

After creating or editing any `.yml` file under `campaign-2026-07-12-the-first/game-2-ck3/mod/`, verify its BOM and indentation:

```powershell
Get-ChildItem "campaign-2026-07-12-the-first\game-2-ck3\mod" -Recurse -File -Filter "*.yml" | ForEach-Object {
  $b = [IO.File]::ReadAllBytes($_.FullName)
  $bom = ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)
  if (-not $bom) { "MISSING BOM: $($_.FullName)" }
}
```

## Restoring a missing UTF-8 BOM (`.yml` and `.txt` files)

CK3's `lexer.cpp:306` also logs missing UTF-8 BOM warnings on `.txt` script files under `common/`, `events/`, and `history/`. When restoring a UTF-8 BOM, strip any leading `0xFEFF` character first so you never write a double BOM:

```powershell
$utf8Bom = New-Object System.Text.UTF8Encoding($true)
$text = [IO.File]::ReadAllText($path, [Text.Encoding]::UTF8)
if ($text.Length -gt 0 -and [int][char]$text[0] -eq 0xFEFF) { $text = $text.Substring(1) }
[IO.File]::WriteAllText($path, $text, $utf8Bom)
```

## If local edits still don't appear in-game: check `ugc_*.mod` overrides

Uploading or subscribing on Steam Workshop creates `ugc_3850701700.mod`, `ugc_3850672571.mod`, and `ugc_3850697580.mod` in `Documents\Paradox Interactive\Crusader Kings III\mod\` pointing to `Steam\steamapps\workshop\content\1158310\...` with identical `name=` strings. If the launcher playset loads the Workshop `ugc_*.mod` copy instead of the local `FCL1_*.mod`, local changes will appear ignored—verify the mounted path in `Documents\Paradox Interactive\Crusader Kings III\logs\debug.log` or `error.log`.
