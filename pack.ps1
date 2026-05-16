# AI Mesh Maker - build script
# Usage: run .\pack.ps1 from the BLENDER-PLUGIN directory
# Output: dist\ai-mesh-maker-vX.Y.Z.zip (drag into Blender > Install from File)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

# 1. Extract version from __init__.py
$initFile = Join-Path $root 'ai_mesh_maker\__init__.py'
if (-not (Test-Path $initFile)) {
    Write-Host "[ERROR] Cannot find $initFile" -ForegroundColor Red
    exit 1
}
$content = Get-Content $initFile -Raw -Encoding utf8
$match = [regex]::Match($content, '"version":\s*\((\d+),\s*(\d+),\s*(\d+)\)')
if (-not $match.Success) {
    Write-Host "[ERROR] No version tuple found in __init__.py" -ForegroundColor Red
    exit 1
}
$version = "$($match.Groups[1].Value).$($match.Groups[2].Value).$($match.Groups[3].Value)"
Write-Host "[INFO] Detected version: v$version"

# 2. Clean __pycache__ and .pyc (keep zip clean)
Get-ChildItem -Path ai_mesh_maker -Recurse -Directory -Filter __pycache__ -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "[CLEAN] Removing $($_.FullName)"
    Remove-Item -Recurse -Force $_.FullName
}
Get-ChildItem -Path ai_mesh_maker -Recurse -Filter *.pyc -ErrorAction SilentlyContinue | ForEach-Object {
    Remove-Item -Force $_.FullName
}

# 3. Prepare output dir
$distDir = Join-Path $root 'dist'
if (-not (Test-Path $distDir)) {
    New-Item -ItemType Directory -Path $distDir | Out-Null
}

$zipName = "ai-mesh-maker-v$version.zip"
$zipPath = Join-Path $distDir $zipName
if (Test-Path $zipPath) {
    Remove-Item -Force $zipPath
    Write-Host "[INFO] Overwrote old zip"
}

# 4. Pack (ai_mesh_maker becomes the top-level dir inside the zip, as Blender expects)
Compress-Archive -Path 'ai_mesh_maker' -DestinationPath $zipPath -CompressionLevel Optimal

$size = (Get-Item $zipPath).Length
$sizeKB = [math]::Round($size / 1024, 1)
Write-Host ""
Write-Host "[OK] Packed" -ForegroundColor Green
Write-Host "    Path: $zipPath"
Write-Host "    Size: $sizeKB KB"
Write-Host ""
Write-Host "Next: send $zipName to testers, ask them to:"
Write-Host "  Edit -> Preferences -> Add-ons -> Install -> pick this zip"
