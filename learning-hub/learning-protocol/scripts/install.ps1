param(
  [string]$SkillsRoot = "$HOME/.agents/skills",
  [switch]$Force,
  [switch]$DryRun
)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ArgsList = @("$ScriptDir/install_skills.py", "--skills-root", $SkillsRoot)
if ($Force) { $ArgsList += "--force" }
if ($DryRun) { $ArgsList += "--dry-run" }
python @ArgsList
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
