# PostFileSave hook: runs the test suite of the project a saved .py, .ts or .tsx file belongs to.
#  - backend/**   : backend\.venv\Scripts\python.exe -m pytest -q --maxfail=1 (exit 5, no tests collected, is a pass)
#  - frontend/**  : npm test -- --run, when frontend/package.json defines a test script
# A project that is not set up yet (no manage.py, no .venv, no package.json) is skipped, not failed.
# Exit 2 with the failing projects on stderr.
. "$PSScriptRoot/common.ps1"

function Invoke-InFolder([string]$folder, [string]$exe, [string[]]$arguments, [int[]]$okCodes = @(0)) {
  Push-Location -LiteralPath (Join-Path $Root $folder)
  try {
    Write-Host "[run-tests] $folder : $exe $($arguments -join ' ')"
    & $exe @arguments | Out-Host
    if ($LASTEXITCODE -notin $okCodes) { return "$folder : exited $LASTEXITCODE" }
  } finally { Pop-Location }
  $null
}

try {
  $event = EventInput
  $targets = @()
  foreach ($path in @(EventPaths $event)) {
    try { $targets += RelPath $path } catch { }   # files outside the repository are ignored
  }
  $targets = @($targets | Where-Object { $_ -match '\.(py|ts|tsx)$' } | Select-Object -Unique)
  if (!$targets.Count) { exit 0 }

  $projects = @($targets | ForEach-Object {
    if ($_ -match '^backend/') { 'backend' } elseif ($_ -match '^frontend/') { 'frontend' }
  } | Select-Object -Unique)

  $failures = @()
  foreach ($project in $projects) {
    if ($project -eq 'backend') {
      $python = Join-Path $Root 'backend/.venv/Scripts/python.exe'
      if (!(Test-Path -LiteralPath (Join-Path $Root 'backend/manage.py')) -or !(Test-Path -LiteralPath $python)) {
        Write-Host '[run-tests] backend : SKIP (backend/manage.py or backend/.venv not set up yet)'; continue
      }
      $failures += Invoke-InFolder 'backend' $python @('-m', 'pytest', '-q', '--maxfail=1') @(0, 5)
    } else {
      $package = Join-Path $Root 'frontend/package.json'
      if (!(Test-Path -LiteralPath $package) -or !(Get-Content -Raw -LiteralPath $package | ConvertFrom-Json).scripts.test) {
        Write-Host '[run-tests] frontend : SKIP (no test script in frontend/package.json)'; continue
      }
      $npm = Get-Command 'npm.cmd' -ErrorAction SilentlyContinue | Select-Object -First 1
      if (!$npm) { $failures += "frontend : 'npm.cmd' is not installed or not on PATH"; continue }
      $failures += Invoke-InFolder 'frontend' $npm.Source @('test', '--', '--run')
    }
  }
  $failures = @($failures | Where-Object { $_ })
  if ($failures.Count) {
    [Console]::Error.WriteLine("[run-tests] FAILED:`n" + ($failures -join "`n"))
    exit 2
  }
  exit 0
} catch {
  [Console]::Error.WriteLine("[run-tests] ERROR: $($_.Exception.Message)")
  exit 2
}