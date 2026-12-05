# Elkana Generate - installer for Windows 10/11, for every AI app on this computer
# (Claude Code, Claude desktop, Codex, Cursor, Gemini CLI, Windsurf, VS Code Copilot, OpenCode).
# No administrator rights needed.
#
#   powershell -ExecutionPolicy Bypass -File install.ps1              install or update everything
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Check       only report, change nothing
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Dev         skip Layerling's production build
#   powershell -ExecutionPolicy Bypass -File install.ps1 -AppsOnly    only add the skill + connector to the AI apps
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Remove      take the skill + connector out of every AI app
param([switch]$Check, [switch]$Dev, [switch]$AppsOnly, [switch]$Remove)
$Skill = Join-Path $PSScriptRoot 'elkana-generate'
if (-not (Test-Path (Join-Path $Skill 'SKILL.md'))) { Write-Host "The elkana-generate folder must sit next to this file."; exit 1 }

if ($AppsOnly -or $Remove) {
  $vpy = Join-Path $env:USERPROFILE '.elkana\venv\Scripts\python.exe'
  if (Test-Path $vpy) { $py = @($vpy) }
  elseif (Get-Command py -ErrorAction SilentlyContinue) { $py = @('py', '-3') }
  elseif (Get-Command python -ErrorAction SilentlyContinue) { $py = @('python') }
  else { Write-Host "Python 3 is needed. Run install.ps1 without -AppsOnly first."; exit 1 }
  $a = @($py | Select-Object -Skip 1) + @((Join-Path $Skill 'scripts\register_clients.py'), '--skill', $Skill)
  if ($Check) { $a += '--check' }
  if ($Remove) { $a += '--remove' }
  & $py[0] @a
  exit $LASTEXITCODE
}
$a = @{}
if ($Check) { $a['Check'] = $true }
if ($Dev) { $a['Dev'] = $true }
& (Join-Path $Skill 'scripts\install.ps1') @a
exit $LASTEXITCODE
