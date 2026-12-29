param(
    [string]$BlenderExe = ""
)

$ErrorActionPreference = "Stop"

if (-not $BlenderExe) {
    $candidates = @(
        "H:\SteamLibrary\steamapps\common\Blender\blender.exe",
        "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
        "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
        "C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
        "C:\Program Files\Blender Foundation\Blender 4.2\blender.exe"
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { $BlenderExe = $c; break }
    }
    if (-not $BlenderExe) {
        $cmd = Get-Command blender -ErrorAction SilentlyContinue
        if ($cmd) { $BlenderExe = $cmd.Source }
    }
}

if (-not $BlenderExe -or -not (Test-Path $BlenderExe)) {
    Write-Error "Blender executable not found. Pass -BlenderExe 'C:\path\to\blender.exe'."
    exit 1
}

$scriptPath = Join-Path $PSScriptRoot "build_skeleton.py"
Write-Host "Running Blender: $BlenderExe" -ForegroundColor Cyan
& $BlenderExe --background --python-exit-code 1 --python $scriptPath
if ($LASTEXITCODE -ne 0) {
    Write-Error "Blender build failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
Write-Host "Siege Skeleton meshes, DDS textures, and .blend source rebuilt successfully!" -ForegroundColor Green
