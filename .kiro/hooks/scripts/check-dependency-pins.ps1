# PreToolUse hook: blocks a write to a dependency manifest whose new content has a loose or missing version
# (range operator, caret or tilde range, wildcard, latest, or a requirements line without ==).
# Every new dependency also needs an ADR in docs/DECISIONS.md before it is added (R-01).
# -Repository scans every manifest in the repository instead (used by validate-release.ps1).
param([switch]$Repository)
. "$PSScriptRoot/common.ps1"
$policy = Policy 'dependency-policy'

function IsManifest([string]$rel) {
  $name = ($rel -split '/')[-1]
  if ($name -in @($policy.manifestFileNames)) { return $true }
  foreach ($pattern in @($policy.manifestFilePatterns)) { if ($name -match $pattern) { return $true } }
  foreach ($pattern in @($policy.manifestPathPatterns)) { if ($rel -match $pattern) { return $true } }
  $false
}

function IsRequirements([string]$rel) {
  foreach ($pattern in @($policy.requirementsPathPatterns)) { if ($rel -match $pattern) { return $true } }
  $false
}

# Returns a violation message, or $null when the content is acceptable.
function FindViolation([string]$rel, [string]$text) {
  $requirements = IsRequirements $rel
  $lineNumber = 0
  foreach ($line in ($text -split "`r?`n")) {
    $lineNumber++
    $exempt = $false
    foreach ($pattern in @($policy.exemptLinePatterns)) { if ($line -match $pattern) { $exempt = $true } }
    if ($exempt) { continue }
    foreach ($rule in @($policy.loosePatterns)) {
      if ($line -match $rule.pattern) { return ('{0} line {1}: {2}: {3}' -f $rel, $lineNumber, $rule.reason, $line.Trim()) }
    }
    if ($requirements -and $line -notmatch '^\s*-' -and $line -notmatch $policy.requirementsRule.pinnedPattern) {
      return ('{0} line {1}: package is not pinned with ==: {2}' -f $rel, $lineNumber, $line.Trim())
    }
  }
  $null
}

$advice = "Pin every dependency to an exact version and record it as an ADR in $($policy.ledger) (R-01)."

try {
  if ($Repository) {
    $excluded = @($policy.scanExcludeDirs)
    $failures = @()
    foreach ($file in Get-ChildItem -LiteralPath $Root -Recurse -File -Force -ErrorAction SilentlyContinue) {
      $rel = RelPath $file.FullName
      if (@($rel -split '/' | Where-Object { $_ -in $excluded }).Count) { continue }
      if (!(IsManifest $rel)) { continue }
      $violation = FindViolation $rel (Get-Content -Raw -LiteralPath $file.FullName)
      if ($violation) { $failures += $violation }
    }
    if ($failures.Count) { [Console]::Error.WriteLine("[dependency-pins] FAILED:`n" + ($failures -join "`n") + "`n$advice"); exit 1 }
    Write-Output '[dependency-pins] PASS (repository scan)'
    exit 0
  }

  $event = EventInput
  if ($null -eq $event) { Block '[dependency-pins] BLOCKED: missing hook input' }
  $manifests = @(@(EventPaths $event) | ForEach-Object { RelPath $_ } | Where-Object { IsManifest $_ })
  if (!$manifests.Count) { exit 0 }

  $toolInput = $event.tool_input
  if ($null -eq $toolInput) { $toolInput = $event }
  $content = @()
  foreach ($field in @('text', 'content', 'newStr', 'new_str', 'file_text', 'newContent')) {
    $property = $toolInput.PSObject.Properties[$field]
    if ($property -and $property.Value) { $content += [string]$property.Value }
  }
  if (!$content.Count) { exit 0 }

  foreach ($rel in $manifests) {
    $violation = FindViolation $rel ($content -join "`n")
    if ($violation) { Block "[dependency-pins] BLOCKED: $violation`n$advice" }
  }
  exit 0
} catch {
  Block "[dependency-pins] BLOCKED: $($_.Exception.Message)"
}