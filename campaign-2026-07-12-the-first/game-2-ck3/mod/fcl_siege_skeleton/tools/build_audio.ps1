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
$syncScript = Join-Path $toolsDir "sync_fmod_event.js"
$customWavDir = Join-Path $toolsDir "audio\custom"
$synthWav = Join-Path $toolsDir "audio\fcl_siege_skeleton_besiege.wav"

function Set-AssetAudioHook([bool]$EnableCustom) {
    $utf8Bom = New-Object System.Text.UTF8Encoding($true)
    $text = [IO.File]::ReadAllText($assetPath, [Text.Encoding]::UTF8)
    if ($text.Length -gt 0 -and [int][char]$text[0] -eq 0xFEFF) { $text = $text.Substring(1) }

    $vanillaLine = 'event = { time = 0.0 soundparameter = { "tier_unit_armourlayer_fullplate" = 0.0 } soundparameter = { "props_wood_metal" = 1.0 } sound = { soundeffect = "event:/SFX/Animations/Units/Infantry/sfx_anim_unit_infantry_besiege" } }'
    $customLine  = 'event = { time = 0.0 trigger_once = yes sound = { soundeffect = "event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege" } }'

    if ($EnableCustom) {
        $replacement = "`t`t# FCL_AUDIO_HOOK_START (managed by tools/build_audio.ps1)`n" +
            "`t`t# Active: custom Siege Skeleton FMOD event (non-master additive bank z_fcl_siege_skeleton.bank + .strings.bank).`n" +
            "`t`t# $vanillaLine`n" +
            "`t`t$customLine`n" +
            "`t`t# FCL_AUDIO_HOOK_END"
    } else {
        $replacement = "`t`t# FCL_AUDIO_HOOK_START (managed by tools/build_audio.ps1)`n" +
            "`t`t# Active: vanilla siege shield-bang SFX fallback.`n" +
            "`t`t# Run tools/build_audio.ps1 -ActivateAudio on Windows (FMOD Studio 2.02.xx) to compile & activate the custom event below.`n" +
            "`t`t$vanillaLine`n" +
            "`t`t# $customLine`n" +
            "`t`t# FCL_AUDIO_HOOK_END"
    }

    $hookPattern = '(?s)\t\t# FCL_AUDIO_HOOK_START.*?# FCL_AUDIO_HOOK_END'
    if (-not [regex]::IsMatch($text, $hookPattern)) {
        Write-Error "Could not find FCL_AUDIO_HOOK_START..FCL_AUDIO_HOOK_END markers in $assetPath"
        exit 1
    }
    $updated = [regex]::Replace($text, $hookPattern, $replacement)
    [IO.File]::WriteAllText($assetPath, $updated, $utf8Bom)
    Write-Host ("Updated audio hook in fcl_siege_skeleton.asset -> " + ($(if ($EnableCustom) { "CUSTOM FMOD EVENT" } else { "VANILLA FALLBACK" }))) -ForegroundColor Cyan
}

if ($UseVanillaAudio) {
    Set-AssetAudioHook -EnableCustom $false
    exit 0
}

# 1. Pick custom WAV from tools/audio/custom/*.wav if provided, else use synthesized placeholder
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $fmodAssetWav) | Out-Null
$customWavs = @(Get-ChildItem $customWavDir -Filter "*.wav" -File -ErrorAction SilentlyContinue | Sort-Object Name)
if ($customWavs.Count -gt 0) {
    Write-Host "Using custom WAV: $($customWavs[0].FullName)" -ForegroundColor Green
    Copy-Item $customWavs[0].FullName $fmodAssetWav -Force
} else {
    if (-not (Test-Path $synthWav)) {
        & python (Join-Path $toolsDir "synth_siege_audio.py")
        if ($LASTEXITCODE -ne 0) {
            Write-Error "synth_siege_audio.py failed with exit code $LASTEXITCODE"
            exit $LASTEXITCODE
        }
        if (-not (Test-Path $synthWav)) {
            Write-Error "Expected synthesized WAV not found after running synth_siege_audio.py: $synthWav"
            exit 1
        }
    }
    Write-Host "Using synthesized placeholder WAV: $synthWav" -ForegroundColor Yellow
    Copy-Item $synthWav $fmodAssetWav -Force
}

# 2. Locate FMOD Studio 2.02.x CLI (`fmodstudiocl.exe` preferred for headless build)
if (-not $FmodStudioExe -and $env:FMOD_STUDIO_EXE) {
    $FmodStudioExe = $env:FMOD_STUDIO_EXE
}
if (-not $FmodStudioExe) {
    $candidates = @(
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.26\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.11\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.24\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.22\fmodstudiocl.exe",
        "C:\Program Files\FMOD SoundSystem\FMOD Studio 2.02.15\fmodstudiocl.exe"
    )
    $globbed = @(Get-ChildItem "C:\Program Files\FMOD SoundSystem" -Filter "fmodstudiocl.exe" -Recurse -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
    $running = @(Get-Process | Where-Object { $_.ProcessName -match 'fmod' -and $_.Path } | ForEach-Object { Join-Path (Split-Path $_.Path -Parent) "fmodstudiocl.exe" })
    $fallback = @("E:\Programs\FMOD Studio\fmodstudiocl.exe")
    foreach ($c in ($candidates + $running + $globbed + $fallback)) {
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

# Clear stale AudioFile metadata so re-import never causes path conflicts, then sync WAV length & non-master bank
Remove-Item (Join-Path $fmodProjDir "Metadata\AudioFile\*.xml") -Force -ErrorAction SilentlyContinue
Write-Host "Syncing FMOD event metadata to WAV length..." -ForegroundColor Cyan
& $FmodStudioExe -script $syncScript $fmodProjFile
if ($LASTEXITCODE -ne 0) {
    Write-Error "FMOD Studio sync script failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

Write-Host "Building FMOD banks with: $FmodStudioExe" -ForegroundColor Cyan
& $FmodStudioExe -build -export-guids $fmodProjFile
if ($LASTEXITCODE -ne 0) {
    Write-Error "FMOD Studio build failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

$builtDir = Join-Path $fmodProjDir "Build\Desktop"
$mainBank = Join-Path $builtDir "z_fcl_siege_skeleton.bank"
$masterBank = Join-Path $builtDir "Master.bank"
$stringsBank = Join-Path $builtDir "Master.strings.bank"

if (-not (Test-Path $mainBank)) {
    Write-Error "Expected built non-master FMOD bank not found: $mainBank"
    exit 1
}
if (-not (Test-Path $masterBank)) {
    Write-Error "Expected built FMOD project master bank not found: $masterBank"
    exit 1
}
if (-not (Test-Path $stringsBank)) {
    Write-Error "Expected built FMOD strings bank not found: $stringsBank"
    exit 1
}

# Verify compiled bank FMT version matches CK3 1.19 (FMOD 2.02 -> FMT version 142, compat 140)
$hdr = [IO.File]::ReadAllBytes($mainBank)
if ($hdr.Length -lt 28) {
    Write-Error "Built FMOD bank is unexpectedly small ($($hdr.Length) bytes): $mainBank"
    exit 1
}
$fmtVer = [BitConverter]::ToUInt32($hdr, 20)
$compatVer = [BitConverter]::ToUInt32($hdr, 24)
if ($compatVer -gt 142) {
    Write-Error "Built bank requires FMOD FMT compat version $compatVer (> 142 / FMOD 2.02). Please rebuild with FMOD Studio 2.02.xx!"
    exit 1
}
Write-Host "Verified bank binary header: FMT=($fmtVer, compat=$compatVer), size=$($hdr.Length) bytes" -ForegroundColor Green

# Copy all three z_-prefixed banks so they ALWAYS load alphabetically AFTER CK3's vanilla Master Bank.bank:
#   - z_fcl_siege_skeleton.bank        (event + FSB5 audio sample data)
#   - z_fcl_siege_skeleton_master.bank (renamed Master.bank; required by FMOD 2.02 to avoid FMOD_ERR_INVALID_HANDLE on update,
#                                       while z_ ordering keeps CK3's vanilla Master Bank / Ambience / Animation / Events 100% intact)
#   - z_fcl_siege_skeleton.strings.bank (renamed Master.strings.bank for event:/ path lookup)
New-Item -ItemType Directory -Force -Path $banksOutDir | Out-Null
Remove-Item (Join-Path $banksOutDir "A_fcl_siege_skeleton*.bank") -Force -ErrorAction SilentlyContinue
Copy-Item $mainBank (Join-Path $banksOutDir "z_fcl_siege_skeleton.bank") -Force
Copy-Item $masterBank (Join-Path $banksOutDir "z_fcl_siege_skeleton_master.bank") -Force
Copy-Item $stringsBank (Join-Path $banksOutDir "z_fcl_siege_skeleton.strings.bank") -Force

Write-Host "Copied z_fcl_siege_skeleton.bank, z_fcl_siege_skeleton_master.bank, and z_fcl_siege_skeleton.strings.bank -> $banksOutDir" -ForegroundColor Green

if ($ActivateAudio) {
    Set-AssetAudioHook -EnableCustom $true
}
