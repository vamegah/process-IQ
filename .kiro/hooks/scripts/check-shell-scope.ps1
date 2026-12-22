# PreToolUse hook for shell tools: blocks the destructive git and delete commands listed in
# .kiro/policies/release-policy.json (deniedShellPatterns). Everything else is allowed.
# To run a blocked command on purpose, run it yourself in a terminal.
. "$PSScriptRoot/common.ps1"
try {
  $event = EventInput
  if ($null -eq $event) { Block '[shell-scope] BLOCKED: missing hook input' }
  $toolInput = $event.tool_input
  if ($null -eq $toolInput) { $toolInput = $event }
  $command = $toolInput.command
  if ($null -eq $command) { exit 0 }  # e.g. a stop action with no command
  if ($command -isnot [string]) { Block '[shell-scope] BLOCKED: unexpected shell payload' }
  $policy = Policy 'release-policy'
  foreach ($rule in @($policy.deniedShellPatterns)) {
    if ($command -match $rule.pattern) {
      Block "[shell-scope] BLOCKED: $($rule.reason). Run it manually if you really intend it."
    }
  }
  exit 0
} catch {
  Block "[shell-scope] BLOCKED: $($_.Exception.Message)"
}
