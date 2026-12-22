# Release validation for UCT ProcessIQ. Windows PowerShell 5.1+. ASCII only.
# Gates: git state, phase scope, dependency pins, spec-first coverage, sensitive file names,
# diff and merge state, then the checks in .kiro/policies/release-policy.json (03-verification.md).
$ErrorActionPreference = 'Stop'
$started = Get-Date
$script:passed = 0

function Invoke-Gate([string]$Name, [scriptblock]$Action) {
  $timer = [Diagnostics.Stopwatch]::StartNew()
  Write-Host "`n[RUN] $Name" -ForegroundColor Cyan
  & $Action
  $script:passed++
  Write-Host ("[PASS] {0} ({1:N2}s)" -f $Name, $timer.Elapsed.TotalSeconds) -ForegroundColor Green
}

function Invoke-Validator([string]$Name, [string[]]$Arguments = @()) {
  $file = Join-Path $PSScriptRoot "$Name.ps1"
  if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Required validator missing: $file" }
  '{}' | & powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File $file @Arguments
  if ($LASTEXITCODE -ne 0) { throw "$Name failed (exit $LASTEXITCODE)" }
}

function Assert-SensitivePaths {
  foreach ($path in @(ChangedPaths)) {
    if ($path -match '(?i)(^|/)\.env\.example$') { continue }
    if ($path -match '(?i)(^|/)(\.env(?:\..*)?|id_rsa|id_ed25519|credentials|.*\.(pem|pfx|p12|key))$') {
      throw "Potential secret file: $path (R-16)"
    }
  }
}

function Assert-RepositoryPolicies {
  Invoke-Validator 'check-phase-scope' @('-Repository')
  Invoke-Validator 'check-dependency-pins' @('-Repository')
  Invoke-Validator 'verify-contract' @('-Mode', 'Audit')
  Assert-SensitivePaths
  GitRun diff --check HEAD -- | Out-Null
  if (@(GitRun ls-files -u).Count -gt 0) { throw 'Unmerged Git index entries detected.' }
}

function Resolve-Executable([string]$exe) {
  if ($exe -match '[\\/]') {
    $full = Join-Path $Root $exe
    if (!(Test-Path -LiteralPath $full -PathType Leaf)) { throw "Executable not found: $exe" }
    return $full
  }
  (Get-Command $exe -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
}

try {
  . "$PSScriptRoot/common.ps1"
  Write-Host '=== PROCESSIQ RELEASE VALIDATION ===' -ForegroundColor Cyan

  Invoke-Gate 'Git repository validation' {
    if (!(IsGitRepo)) { throw 'Not a git repository.' }
    $gitRoot = GitRun rev-parse --show-toplevel
    if ([IO.Path]::GetFullPath($gitRoot) -ne $Root) { throw 'Governance scripts must be inside the repository root.' }
    GitRun rev-parse --verify HEAD | Out-Null
  }
  Invoke-Gate 'Phase scope enforcement' { Invoke-Validator 'check-phase-scope' @('-Repository') }
  Invoke-Gate 'Dependency pin enforcement' { Invoke-Validator 'check-dependency-pins' @('-Repository') }
  Invoke-Gate 'Spec-first coverage' { Invoke-Validator 'verify-contract' @('-Mode', 'Audit') }
  Invoke-Gate 'Sensitive filename detection' { Assert-SensitivePaths }
  Invoke-Gate 'Git diff validation' {
    GitRun diff --check HEAD -- | Out-Null
    if (@(GitRun ls-files -u).Count -gt 0) { throw 'Unmerged Git index entries detected.' }
  }

  $policy = Policy 'release-policy'
  if ($null -eq $policy.checks -or @($policy.checks).Count -eq 0) { throw 'Configure at least one release check in release-policy.json.' }

  foreach ($check in $policy.checks) {
    if ($check.requiresPath -and !(Test-Path -LiteralPath (Join-Path $Root $check.requiresPath))) {
      Write-Host "[SKIP] $($check.name): $($check.requiresPath) does not exist yet"
      continue
    }
    $exe = Resolve-Executable ([string]$check.executable)
    $checkArgs = @($check.arguments | ForEach-Object { [string]$_ })
    $okCodes = @(0)
    if ($check.allowedExitCodes) { $okCodes = @($check.allowedExitCodes | ForEach-Object { [int]$_ }) }
    $folder = $Root
    if ($check.workingDirectory) { $folder = Join-Path $Root $check.workingDirectory }
    Invoke-Gate ("{0}: {1} {2}" -f $check.name, $check.executable, ($checkArgs -join ' ')) {
      Push-Location -LiteralPath $folder
      try {
        & $exe @checkArgs
        if ($LASTEXITCODE -notin $okCodes) { throw "Release check failed: $($check.name) (exit $LASTEXITCODE)" }
      } finally { Pop-Location }
    }
  }

  # Tests and builds may generate files, so recheck repository policies before any commit.
  Invoke-Gate 'Final repository policy revalidation' { Assert-RepositoryPolicies }

  Write-Host ("`n[PASS] Release validation complete. Gates passed: {0}. Elapsed: {1:N2}s" -f $script:passed, ((Get-Date) - $started).TotalSeconds) -ForegroundColor Green
  exit 0
} catch {
  [Console]::Error.WriteLine("[BLOCKED] Release validation failed: " + $_.Exception.Message)
  exit 1
}