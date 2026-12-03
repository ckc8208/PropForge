<#
.SYNOPSIS
  Validates and builds the installable PropForge extension ZIP (offline, nothing is installed).
.PARAMETER Blender
  Path to blender.exe (5.3+). Falls back to $env:BLENDER_EXE, then PATH.
.EXAMPLE
  .\tools\build_extension.ps1 -Blender "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe"
  Output: dist\propforge-<version>.zip (git-ignored via *.zip)
#>
param([string]$Blender = $env:BLENDER_EXE)
$ErrorActionPreference = 'Stop'

if (-not $Blender) {
    $cmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($cmd) { $Blender = $cmd.Source }
}
if (-not $Blender -or -not (Test-Path -LiteralPath $Blender)) {
    Write-Error "blender.exe not found. Pass -Blender <path> or set BLENDER_EXE."
    exit 2
}

$repo = Split-Path -Parent $PSScriptRoot
$source = Join-Path $repo 'propforge'
$dist = Join-Path $repo 'dist'
New-Item -ItemType Directory -Force $dist | Out-Null

& $Blender --factory-startup --offline-mode --command extension validate $source
if ($LASTEXITCODE -ne 0) { Write-Error "Extension validation failed."; exit $LASTEXITCODE }
& $Blender --factory-startup --offline-mode --command extension build --source-dir $source --output-dir $dist
if ($LASTEXITCODE -ne 0) { Write-Error "Extension build failed."; exit $LASTEXITCODE }
$manifest = Get-Content -LiteralPath (Join-Path $source 'blender_manifest.toml') -Raw
if ($manifest -notmatch '(?m)^version\s*=\s*"([^"]+)"') { throw 'Manifest version is missing' }
$package = Join-Path $dist ('propforge-' + $Matches[1] + '.zip')
& $Blender --factory-startup --offline-mode --command extension validate $package
if ($LASTEXITCODE -ne 0) { throw 'Built ZIP validation failed' }
$checksum = (Get-FileHash -LiteralPath $package -Algorithm SHA256).Hash.ToLowerInvariant()
Set-Content -LiteralPath ($package + '.sha256') -Encoding utf8 -Value ($checksum + '  ' + (Split-Path $package -Leaf))
Get-Item -LiteralPath $package | Select-Object Name, Length
Write-Output ('SHA256: ' + $checksum)
