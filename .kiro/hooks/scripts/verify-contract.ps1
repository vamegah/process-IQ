# Spec-first gate (AGENTS.md, R-07, R-17).
# A write to a phase-gated area is allowed only when some .kiro/specs/*/design.md names that area:
#   backend/apps/<app>/        -> design.md contains "apps/<app>/"
#   backend/ai_engine/         -> design.md contains "ai_engine/"
#   frontend/src/app/<route>/  -> design.md contains "`/<route>`"
#   frontend/src/features/<f>/ -> design.md contains "features/<f>/"
# -Mode PreWrite reads the hook event from stdin and blocks (exit 2). It does not need git.
# -Mode Audit checks every changed file in the git working tree; it is skipped outside a git repository.
param(
  [ValidateSet('PreWrite', 'Audit')]
  [string]$Mode = 'Audit'
)
. "$PSScriptRoot/common.ps1"

function AreaToken($area) {
  switch ($area.Kind) {
    'backendApps'      { "apps/$($area.Name)/" }
    'backendPackages'  { "$($area.Name)/" }
    'frontendRoutes'   { '`/' + $area.Name + '`' }
    'frontendFeatures' { "features/$($area.Name)/" }
  }
}

function DesignTexts {
  $specs = Join-Path $Root '.kiro/specs'
  if (!(Test-Path -LiteralPath $specs -PathType Container)) { return @() }
  @(Get-ChildItem -LiteralPath $specs -Directory | ForEach-Object {
    $design = Join-Path $_.FullName 'design.md'
    if (Test-Path -LiteralPath $design -PathType Leaf) {
      [pscustomobject]@{ Spec = $_.Name; Text = (Get-Content -Raw -LiteralPath $design) }
    }
  })
}

function AssertSpecCovers([string]$rel, $designs) {
  $area = PathArea $rel
  if ($null -eq $area) { return }
  $token = AreaToken $area
  foreach ($design in $designs) {
    if ($design.Text -and $design.Text.Contains($token)) { return }
  }
  throw "SPEC-FIRST: $rel is in area '$($area.Name)', but no .kiro/specs/*/design.md names it (expected the text $token). Write or update the spec design before implementing (AGENTS.md, R-07)."
}

try {
  if ($Mode -eq 'PreWrite') {
    $event = EventInput
    if ($null -eq $event) { Block '[spec-first] BLOCKED: missing hook input' }
    $paths = @(EventPaths $event)
    if (!$paths.Count) { Block '[spec-first] BLOCKED: cannot determine the target path of this write' }
    $rels = @($paths | ForEach-Object { RelPath $_ })
  } else {
    if (!(IsGitRepo)) { Write-Output '[spec-first] SKIP: not a git repository; audit needs git'; exit 0 }
    $rels = @(ChangedPaths | ForEach-Object { $_.Replace('\', '/') })
  }
  $designs = DesignTexts
  foreach ($rel in $rels) { AssertSpecCovers $rel $designs }
  Write-Output "[spec-first] PASS ($Mode)"
  exit 0
} catch {
  Block "[spec-first] BLOCKED: $($_.Exception.Message)"
}