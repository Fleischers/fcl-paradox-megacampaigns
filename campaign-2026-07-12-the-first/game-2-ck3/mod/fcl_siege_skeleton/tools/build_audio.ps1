param(
    [string]$FmodStudioExe = "",
    [switch]$ActivateAudio,
    [switch]$UseVanillaAudio
)

$ErrorActionPreference = "Stop"

$toolsDir = $PSScriptRoot
$modRoot = Split-Path -Parent $toolsDir
$assetPath = Join-Path $modRoot "gfx\models\units\infantry\fcl_siege_skeleton\fcl_siege_skeleton.asset"
$banksOutDir = Join-Path $modRoot "sound\banks"
$fmodProjDir = Join-Path $toolsDir "fmod_project"
$fmodProjFile = Join-Path $fmodProjDir "fcl_siege_skeleton.fspro"
$fmodAssetWav = Join-Path $fmodProjDir "Assets\fcl_siege_skeleton_besiege.wav"
$customWavDir = Join-Path $toolsDir "audio\custom"
$synthWav = Join-Path $toolsDir "audio\fcl_siege_skeleton_besiege.wav"

function Set-AssetAudioHook([bool]$EnableCustom) {
    $utf8Bom = New-Object System.Text.UTF8Encoding($true)
    $text = [IO.File]::ReadAllText($assetPath, [Text.Encoding]::UTF8)
    if ($text.Length -gt 0 -and [int][char]$text[0] -eq 0xFEFF) { $text = $text.Substring(1) }

    $vanillaLine = 'event = { time = 0.0 soundparameter = { "tier_unit_armourlayer_fullplate" = 0.0 } soundparameter = { "props_wood_metal" = 1.0 } sound = { soundeffect = "event:/SFX/Animations/Units/Infantry/sfx_anim_unit_infantry_besiege" } }'
    $customLine  = 'event = { time = 0.0 sound = { soundeffect = "event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege" } }'

    if ($EnableCustom) {
        $replacement = "`t`t# FCL_AUDIO_HOOK_START (managed by tools/build_audio.ps1)`n" +
            "`t`t# Active: custom Siege Skeleton FMOD event (requires sound/banks/A_fcl_siege_skeleton.bank + .strings.bank).`n" +
            "`t`t# $vanillaLine`n" +
            "`t`t$customLine`n" +
            "`t`t# FCL_AUDIO_HOOK_END"
    } else {
        $replacement = "`t`t# FCL_AUDIO_HOOK_START (managed by tools/build_audio.ps1)`n" +
            "`t`t# Active by default: vanilla siege shield-bang SFX (keeps error.log completely clean until FMOD bank is built).`n" +
            "`t`t# After running tools/build_audio.ps1 -ActivateAudio (requires FMOD Studio 2.02.11), the custom event below activates.`n" +
            "`t`t$vanillaLine`n" +
            "`t`t# $customLine`n" +
            "`t`t# FCL_AUDIO_HOOK_END"
    }

    $updated = [regex]::Replace($text, '(?s)\t\t# FCL_AUDIO_HOOK_START.*?# FCL_AUDIO_HOOK_END', $replacement)
    [IO.File]::WriteAllText($assetPath, $updated, $utf8Bom)
    Write-Host ("Updated audio hook in fcl_siege_skeleton.asset -> " + ($(if ($EnableCustom) { "CUSTOM FMOD EVENT" } else { "VANILLA FALLBACK" }))) -ForegroundColor Cyan
}

if ($UseVanillaAudio) {
    Set-AssetAudioHook -EnableCustom $false
    exit 0
}

# 1. Pick custom WAV from tools/audio/custom/*.wav if provided, else use synthesized placeholder
$customWavs = @(Get-ChildItem $customWavDir -Filter "*.wav" -File -ErrorAction SilentlyContinue | Sort-Object Name)
if ($customWavs.Count -gt 0) {
    Write-Host "Using custom WAV: $($customWavs[0].FullName)" -ForegroundColor Green
    Copy-Item $customWavs[0].FullName $fmodAssetWav -Force
} else {
    if (-not (Test-Path $synthWav)) {
        python (Join-Path $toolsDir "synth_siege_audio.py")
    }
    Write-Host "Using synthesized placeholder WAV: $synthWav" -ForegroundColor Yellow
    Copy-Item $synthWav $fmodAssetWav -Force
}

# 2. Locate FMOD Studio 2.02.x CLI (`fmodstudiocl.exe` preferred for headless build)
if (-not $FmodStudioExe) {
    $candidates = @(
        "E:\Programs\FMOD Studio\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.26\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.11\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.24\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.22\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.15\fmodstudiocl.exe"
    )
    $globbed = Get-ChildItem "C:\Program Files\FMOD SoundSystem" -Filter "fmodstudiocl.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName
    $running = Get-Process | Where-Object { $_.ProcessName -match 'fmod' -and $_.Path } | ForEach-Object { Join-Path (Split-Path $_.Path -Parent) "fmodstudiocl.exe" }
    foreach ($c in ($candidates + $running + $globbed)) {
        if ($c -and (Test-Path $c)) { $FmodStudioExe = $c; break }
    }
}

if (-not $FmodStudioExe -or -not (Test-Path $FmodStudioExe)) {
    Write-Warning "FMOD Studio 2.02.x CLI (fmodstudiocl.exe) was not found on this PC."
    Write-Host "Install FMOD Studio 2.02.xx (e.g. 2.02.11 or 2.02.26) from https://www.fmod.com/download (select Version 2.02)." -ForegroundColor Yellow
    Write-Host "NOTE: FMOD Studio 2.03 / 2.04 banks are NOT compatible with CK3 1.19 (FMOD Runtime 2.02.11 throws FMOD_ERR_VERSION)." -ForegroundColor Red
    Write-Host "Then pass -FmodStudioExe 'path\to\fmodstudiocl.exe' or re-run: .\tools\build_audio.ps1 -ActivateAudio"
    exit 1
}

# Guard against incompatible FMOD Studio 2.03 / 2.04 installations (when version metadata is present)
$fmodVer = (Get-Item $FmodStudioExe).VersionInfo.ProductVersion
if ($fmodVer -and ($fmodVer -notmatch '^2\.0?2\.')) {
    Write-Error "Incompatible FMOD Studio version detected: $fmodVer ($FmodStudioExe). CK3 1.19 embeds FMOD Runtime 2.02.11 and will fail with FMOD_ERR_VERSION on 2.03/2.04 banks."
    exit 1
}

Write-Host "Building FMOD banks with: $FmodStudioExe" -ForegroundColor Cyan
& $FmodStudioExe -build $fmodProjFile
if ($LASTEXITCODE -ne 0) {
    Write-Error "FMOD Studio build failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

$builtDir = Join-Path $fmodProjDir "Build\Desktop"
$mainBank = Join-Path $builtDir "A_fcl_siege_skeleton.bank"
$stringsBank = Join-Path $builtDir "A_fcl_siege_skeleton.strings.bank"

# Verify compiled bank FMT version matches CK3 1.19 (FMOD 2.02 -> FMT version 142, compat 140)
$hdr = [IO.File]::ReadAllBytes($mainBank)
$fmtVer = [BitConverter]::ToUInt32($hdr, 20)
$compatVer = [BitConverter]::ToUInt32($hdr, 24)
if ($compatVer -gt 142) {
    Write-Error "Built bank requires FMOD FMT compat version $compatVer (> 142 / FMOD 2.02). Please rebuild with FMOD Studio 2.02.xx!"
    exit 1
}
Write-Host "Verified bank binary header: FMT=($fmtVer, compat=$compatVer), size=$($hdr.Length) bytes" -ForegroundColor Green

New-Item -ItemType Directory -Force -Path $banksOutDir | Out-Null
Copy-Item $mainBank (Join-Path $banksOutDir "A_fcl_siege_skeleton.bank") -Force
Copy-Item $stringsBank (Join-Path $banksOutDir "A_fcl_siege_skeleton.strings.bank") -Force

Write-Host "Copied A_fcl_siege_skeleton.bank and A_fcl_siege_skeleton.strings.bank -> $banksOutDir" -ForegroundColor Green

if ($ActivateAudio) {
    Set-AssetAudioHook -EnableCustom $true
}
