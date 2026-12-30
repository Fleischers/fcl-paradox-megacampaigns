param(
    [string]$SkyrimDataDir = "",
    [string]$PythonExe = "",
    [double]$JawOpenDeg = 32.0
)

$ErrorActionPreference = "Stop"

if (-not $SkyrimDataDir) {
    if ($env:SKYRIM_DATA_DIR -and (Test-Path $env:SKYRIM_DATA_DIR)) {
        $SkyrimDataDir = $env:SKYRIM_DATA_DIR
    } else {
        $candidates = @(
            "M:\SteamLibrary\steamapps\common\Skyrim\Data",
            "C:\Program Files (x86)\Steam\steamapps\common\Skyrim\Data",
            "D:\SteamLibrary\steamapps\common\Skyrim\Data",
            "E:\SteamLibrary\steamapps\common\Skyrim\Data",
            "G:\SteamLibrary\steamapps\common\Skyrim\Data"
        )
        foreach ($c in $candidates) {
            if (Test-Path $c) { $SkyrimDataDir = $c; break }
        }
    }
}

if (-not $SkyrimDataDir -or -not (Test-Path $SkyrimDataDir)) {
    Write-Error "Skyrim Data directory not found. Pass -SkyrimDataDir 'M:\SteamLibrary\steamapps\common\Skyrim\Data'."
    exit 1
}

if (-not $PythonExe) {
    $pyCandidates = @(
        "C:\Python311\python.exe",
        "C:\Python312\python.exe",
        "C:\Python313\python.exe"
    )
    foreach ($p in $pyCandidates) {
        if (Test-Path $p) { $PythonExe = $p; break }
    }
    if (-not $PythonExe) {
        $cmd = Get-Command python -ErrorAction SilentlyContinue
        if ($cmd) { $PythonExe = $cmd.Source }
    }
}

if (-not $PythonExe -or -not (Test-Path $PythonExe)) {
    Write-Error "Python 3 executable not found. Pass -PythonExe 'C:\Python311\python.exe'."
    exit 1
}

$scriptPath = Join-Path $PSScriptRoot "import_skyrim_assets.py"
Write-Host "Importing local Skyrim assets from: $SkyrimDataDir" -ForegroundColor Cyan
& $PythonExe $scriptPath --skyrim-data $SkyrimDataDir --jaw-open-deg $JawOpenDeg
if ($LASTEXITCODE -ne 0) {
    Write-Error "Skyrim asset import failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

Write-Host "Local Skyrim skeleton, Banded Iron Shield, and Ancient Nord Sword imported successfully!" -ForegroundColor Green
Write-Host "Reminder: Do NOT commit or redistribute Skyrim-derived .mesh/.dds files." -ForegroundColor Yellow
