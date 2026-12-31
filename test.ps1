# Local-only tests. No game launch, capture or changes to the active save.
[CmdletBinding()]
param([switch] $FullRoute)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot 'work\recordlab_deps\venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw 'Run setup.ps1 first.' }

function Invoke-TasTest([string[]] $Options) {
    Write-Host "Testing $($Options -join ' ')"
    & $python -B -X utf8 @Options
    if ($LASTEXITCODE -ne 0) { throw "Test failed ($LASTEXITCODE)" }
}

Push-Location (Join-Path $PSScriptRoot 'work')
try {
    Invoke-TasTest @('-m', 'unittest', 'tail_checks', 'live_policy_checks', 'save_rotation_checks',
        'display_recovery_checks', 'deferred_read_checks', 'region_checks', 'window_region_checks',
        'recorder.continued_timeline_checks')
    foreach ($file in @('tas_audit.py', 'recorder/ls_checks.py', 'three_checks.py',
                         'recorder/sidebar_test.py', 'v0late_edit.py')) {
        Invoke-TasTest @($file)
    }
    if ($FullRoute) { Invoke-TasTest @('live_policy_chain.py', '124') }
} finally {
    Pop-Location
}
