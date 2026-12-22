# Shared helpers for the Kiro hook scripts. Windows PowerShell 5.1 compatible. ASCII only.
$ErrorActionPreference = 'Stop'
$Root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..')).TrimEnd('\', '/')
Set-Location -LiteralPath $Root

function Policy($name) {
  $file = Join-Path $Root ".kiro/policies/$name.json"
  if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Policy file missing: .kiro/policies/$name.json" }
  Get-Content -Raw -LiteralPath $file | ConvertFrom-Json
}

# Windows PowerShell 5.1 turns native stderr into a terminating error under 'Stop', so relax it here.
function IsGitRepo {
  if (!(Get-Command git -ErrorAction SilentlyContinue)) { return $false }
  $previous = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  try { $null = & git -C $Root rev-parse --show-toplevel 2>$null; $LASTEXITCODE -eq 0 }
  finally { $ErrorActionPreference = $previous }
}

function GitRun {
  $output = & git @args
  if ($LASTEXITCODE -ne 0) { throw "Git failed: git $($args -join ' ')" }
  $output
}

# Reads the hook event JSON from stdin. Returns $null when stdin is empty.
function EventInput {
  $raw = [Console]::In.ReadToEnd()
  if (!$raw -or !$raw.Trim()) { return $null }
  $raw | ConvertFrom-Json
}

# Collects every file path a tool call or file event refers to.
function EventPaths($event) {
  $paths = @()
  if ($null -eq $event) { return $paths }
  $sources = @($event, $event.tool_input, $event.toolInput, $event.input) | Where-Object { $null -ne $_ }
  $fields = @('path', 'filePath', 'file_path', 'file', 'targetFile', 'target_file', 'targetPath', 'target_path',
              'sourcePath', 'destinationPath', 'oldPath', 'newPath', 'paths')
  foreach ($source in $sources) {
    if ($source -is [string]) { continue }
    foreach ($field in $fields) {
      $property = $source.PSObject.Properties[$field]
      if ($property -and $property.Value) { $paths += @($property.Value | ForEach-Object { [string]$_ }) }
    }
  }
  @($paths | Where-Object { $_ } | Select-Object -Unique)
}

# Returns the repository-relative path with forward slashes, or throws when the path leaves the repository.
function RelPath([string]$path) {
  if (!$path -or $path -match '[\x00-\x1f*?<>|]') { throw "Invalid path: $path" }
  if ([IO.Path]::IsPathRooted($path)) { $full = [IO.Path]::GetFullPath($path) }
  else { $full = [IO.Path]::GetFullPath((Join-Path $Root $path)) }
  if ($full.TrimEnd('\', '/') -ieq $Root) { return '' }
  $prefix = $Root + [IO.Path]::DirectorySeparatorChar
  if (!$full.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) { throw "Outside repository: $path" }
  $full.Substring($prefix.Length).Replace('\', '/')
}

# Classifies a repository-relative path into a phase-gated area of the ProcessIQ monorepo.
# Returns $null for paths that are not phase-gated (backend/config, frontend/src/components, docs, ...).
function PathArea([string]$rel) {
  if ($rel -match '^backend/apps/([^/]+)/') { return [pscustomobject]@{ Kind = 'backendApps'; Name = $Matches[1] } }
  if ($rel -match '^backend/(ai_engine)/') { return [pscustomobject]@{ Kind = 'backendPackages'; Name = $Matches[1] } }
  if ($rel -match '^frontend/src/app/([^/(]+)/') { return [pscustomobject]@{ Kind = 'frontendRoutes'; Name = $Matches[1] } }
  if ($rel -match '^frontend/src/features/([^/]+)/') { return [pscustomobject]@{ Kind = 'frontendFeatures'; Name = $Matches[1] } }
  $null
}

# Throws when a write to the path is not allowed for the current spec (see .kiro/policies/phase-scope.json).
function AssertPath([string]$path) {
  $rel = RelPath $path
  $cursor = Join-Path $Root $rel
  while ($cursor -and $cursor.TrimEnd('\', '/') -ine $Root) {
    if (Test-Path -LiteralPath $cursor) {
      if ((Get-Item -Force -LiteralPath $cursor).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Reparse point: $cursor" }
    }
    $cursor = Split-Path -Parent $cursor
  }
  $policy = Policy 'phase-scope'
  $name = ($rel -split '/')[-1]
  if ($name -in @($policy.allowedPaths) -or $rel -in @($policy.allowedPaths)) { return $rel }
  foreach ($rule in $policy.blockedPaths) {
    $isPrefix = $rule.EndsWith('/') -or $rule.EndsWith('.')
    if ($rel -ieq $rule.TrimEnd('/') -or $name -ieq $rule) { throw "Blocked path: $rel" }
    if ($isPrefix -and ($rel.StartsWith($rule, [StringComparison]::OrdinalIgnoreCase) -or $name.StartsWith($rule, [StringComparison]::OrdinalIgnoreCase))) { throw "Blocked path: $rel" }
  }
  $area = PathArea $rel
  if ($area) {
    $scope = PhaseAreas $policy $area.Kind
    if ($area.Name -in $scope.Future -and $area.Name -notin $scope.Open) {
      $owner = $scope.Owner[$area.Name]
      throw "Blocked: $rel belongs to '$($area.Name)', which spec $owner builds (R-07). Current spec: $($policy.currentSpec). Open areas: $(@($scope.Open) -join ', ')"
    }
  }
  $rel
}

# Splits one area kind into areas open now (current and earlier specs) and areas owned by later specs.
function PhaseAreas($policy, [string]$kind) {
  $order = @($policy.specOrder)
  $current = [array]::IndexOf($order, [string]$policy.currentSpec)
  if ($current -lt 0) { throw "currentSpec '$($policy.currentSpec)' is not in specOrder" }
  $open = @(); $future = @(); $owner = @{}
  for ($i = 0; $i -lt $order.Count; $i++) {
    $names = @($policy.specAreas.($order[$i]).$kind)
    foreach ($n in $names) { if (-not $owner.ContainsKey($n)) { $owner[$n] = $order[$i] } }
    if ($i -le $current) { $open += $names } else { $future += $names }
  }
  [pscustomobject]@{ Open = $open; Future = $future; Owner = $owner }
}

function ChangedPaths {
  @(GitRun -c core.quotepath=false diff --name-only --no-renames HEAD --) +
  @(GitRun -c core.quotepath=false ls-files --others --exclude-standard) | Where-Object { $_ }
}

# Blocks a PreToolUse action: Kiro blocks on exit code 2 and shows stderr.
function Block([string]$message) {
  [Console]::Error.WriteLine($message)
  exit 2
}