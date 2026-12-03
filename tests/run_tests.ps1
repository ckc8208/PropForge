<#
.SYNOPSIS
  Runs the PropForge Blender baseline tests headlessly.
.PARAMETER Blender
  Path to blender.exe (Blender 5.3). Falls back to $env:BLENDER_EXE, then PATH.
.PARAMETER Fast
  Skip the slow render/export integration tests.
.PARAMETER AllowOtherVersion
  Do not fail when Blender is not 5.3.x.
.EXAMPLE
  .\tests\run_tests.ps1 -Blender "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
#>
param(
    [string]$Blender = $env:BLENDER_EXE,
    [switch]$Fast,
    [switch]$AllowOtherVersion,
    [switch]$VerboseTests,
    [ValidateSet('baseline', 'extension', 'all')]
    [string]$Suite = 'all'
)
$ErrorActionPreference = 'Stop'

if (-not $Blender) {
    $cmd = Get-Command blender -ErrorAction SilentlyContinue
    if ($cmd) { $Blender = $cmd.Source }
}
if (-not $Blender -or -not (Test-Path -LiteralPath $Blender)) {
    Write-Error "blender.exe not found. Pass -Blender <path> or set BLENDER_EXE."
    exit 2
}

$repo   = Split-Path -Parent $PSScriptRoot
$runners = @()
if ($Suite -in 'baseline', 'all')  { $runners += Join-Path $PSScriptRoot 'blender_baseline\run_baseline.py' }
if ($Suite -in 'extension', 'all') { $runners += Join-Path $PSScriptRoot 'extension\run_extension.py' }
$oldAllowVersion = $env:PROPFORGE_ALLOW_OTHER_VERSION
if ($AllowOtherVersion) { $env:PROPFORGE_ALLOW_OTHER_VERSION = '1' }

$extra = @()
if ($Fast) { $extra += '--fast' }
if ($VerboseTests) { $extra += '-v' }

Push-Location $repo
try {
    $worst = 0
    foreach ($runner in $runners) {
        & $Blender --background --factory-startup --offline-mode --python-exit-code 1 --python $runner -- @extra
        if ($LASTEXITCODE -ne 0) { $worst = $LASTEXITCODE }
    }
    exit $worst
} finally {
    $env:PROPFORGE_ALLOW_OTHER_VERSION = $oldAllowVersion
    Pop-Location
}
