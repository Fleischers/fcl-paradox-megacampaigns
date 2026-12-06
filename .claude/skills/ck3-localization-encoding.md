---
name: ck3-localization-encoding
description: Prevent and diagnose missing CK3 localization (raw keys in-game) caused by stripped UTF-8 BOM headers or formatting issues in .yml files.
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

## Restoring a missing UTF-8 BOM

If any `.yml` file is missing its BOM, rewrite it with `UTF8Encoding($true)`:

```powershell
$utf8Bom = New-Object System.Text.UTF8Encoding($true)
$text = [IO.File]::ReadAllText($path, [Text.Encoding]::UTF8)
[IO.File]::WriteAllText($path, $text, $utf8Bom)
```
