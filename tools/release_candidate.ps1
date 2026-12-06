<#
.SYNOPSIS
  Run the complete offline release gate and promote the verified ZIP to dist.
  No API calls, downloads, commits, pushes, or publication are performed.
#>
param(
    [string]$Blender = $env:BLENDER_EXE,
    [switch]$RequireGpu
)
$ErrorActionPreference = 'Stop'
if (-not $Blender) {
    $command = Get-Command blender -ErrorAction SilentlyContinue
    if ($command) { $Blender = $command.Source }
    else { $Blender = 'C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe' }
}
if (-not (Test-Path -LiteralPath $Blender -PathType Leaf)) {
    throw 'Blender was not found. Configure BLENDER_EXE for this workstation.'
}
$gateArgs = @()
if ($RequireGpu) { $gateArgs += '--require-gpu' }
& $Blender --background --factory-startup --offline-mode --python-exit-code 1 --python (Join-Path $PSScriptRoot 'release_gate.py') -- @gateArgs
if ($LASTEXITCODE -ne 0) { throw "Release gate failed (exit $LASTEXITCODE). See tests/_output/release-gate/latest.json." }
