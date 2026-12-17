# elkana-generate installer for Windows 10/11 (PowerShell, no administrator rights needed).
# Sets up everything the skill needs, skips whatever is already there, and can be run again
# at any time (it then updates the skill and the tools).
#
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1           install / update
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Check    only report, change nothing
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -Dev      Layerling as a dev server (no production build)
#
# Every step prints one status line:  OK | DONE | SKIP | MISSING (with the fix) | WARN
# Exit code 0 = ready; 2 = something is MISSING that the user has to do (see the summary).

param([switch]$Check, [switch]$Dev)
$ErrorActionPreference = 'Continue'
$SkillDir = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$ElkanaHome = if ($env:ELKANA_HOME) { $env:ELKANA_HOME } else { Join-Path $env:USERPROFILE '.elkana' }
$Port = if ($env:LAYERLING_PORT) { $env:LAYERLING_PORT } else { '3000' }
$Url = "http://127.0.0.1:$Port"
$Bin = Join-Path $ElkanaHome 'bin'
$script:Missing = @()

function Ok($m)   { Write-Host "OK      $m" }
function Done($m) { Write-Host "DONE    $m" }
function Skip($m) { Write-Host "SKIP    $m" }
function Warn($m) { Write-Host "WARN    $m" }
function Miss($m) { Write-Host "MISSING $m"; $script:Missing += $m }
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}
function Winget-Install($id, $what) {
  if (-not (Have 'winget')) { Miss "$what (winget is missing: install 'App Installer' from the Microsoft Store, then run the install again)"; return $false }
  Write-Host "        installing $what ..."
  winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements --scope user *> $null
  if ($LASTEXITCODE -ne 0) { winget install --id $id -e --silent --accept-package-agreements --accept-source-agreements *> $null }
  Refresh-Path
  return ($LASTEXITCODE -eq 0)
}

Write-Host "elkana-generate installer (Windows)  skill: $SkillDir  home: $ElkanaHome"
if ($Check) { Write-Host "(check only: nothing will be changed)" }
New-Item -ItemType Directory -Force $Bin | Out-Null

# ---------- 1. Git ----------
if (Have 'git') { Ok "Git" }
elseif ($Check) { Miss "Git" }
elseif (Winget-Install 'Git.Git' 'Git') { if (Have 'git') { Done "Git" } else { Miss "Git: close this window, open a new one and run the install again" } }

# ---------- 2. Node.js >= 22.18 ----------
function Node-Ok {
  if (-not (Have 'node')) { return $false }
  & node -e "const [a,b]=process.versions.node.split('.').map(Number);process.exit(a>22||(a===22&&b>=18)?0:1)" 2>$null
  return ($LASTEXITCODE -eq 0)
}
if (Node-Ok) { Ok "Node.js $(node -v)" }
elseif ($Check) { Miss "Node.js 22.18 or newer" }
else {
  Winget-Install 'OpenJS.NodeJS.LTS' 'Node.js LTS' | Out-Null
  if (Node-Ok) { Done "Node.js $(node -v)" } else { Miss "Node.js 22.18+: install the LTS from https://nodejs.org, then run the install again" }
}
$Node = (Get-Command node -ErrorAction SilentlyContinue).Source

# ---------- 3. Python 3.10-3.13 ----------
$Py = $null
foreach ($v in '3.12', '3.13', '3.11', '3.10') {
  if (Have 'py') { & py "-$v" -c "import sys" 2>$null; if ($LASTEXITCODE -eq 0) { $Py = @('py', "-$v"); break } }
}
if (-not $Py -and (Have 'python')) {
  & python -c "import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)" 2>$null
  if ($LASTEXITCODE -eq 0) { $Py = @('python') }
}
if ($Py) { Ok "Python ($($Py -join ' '))" }
elseif ($Check) { Miss "Python 3.10-3.13" }
else {
  Winget-Install 'Python.Python.3.12' 'Python 3.12' | Out-Null
  if (Have 'py') { $Py = @('py', '-3.12'); Done "Python 3.12" } else { Miss "Python 3.12: install it from https://www.python.org/downloads/ (tick 'Add to PATH'), then run the install again" }
}

# ---------- 4. OpenSCAD ----------
function Find-OpenSCAD {
  foreach ($c in "$env:ProgramFiles\OpenSCAD (Nightly)\openscad.com", "$env:ProgramFiles\OpenSCAD\openscad.com",
                 "$env:LOCALAPPDATA\Programs\OpenSCAD (Nightly)\openscad.com", "$env:LOCALAPPDATA\Programs\OpenSCAD\openscad.com",
                 "$env:ProgramFiles\OpenSCAD (Nightly)\openscad.exe", "$env:ProgramFiles\OpenSCAD\openscad.exe") {
    if (Test-Path $c) { return $c }
  }
  $g = Get-Command openscad -ErrorAction SilentlyContinue
  if ($g) { return $g.Source }
  return $null
}
$OpenSCAD = Find-OpenSCAD
if ($OpenSCAD) { Ok "OpenSCAD ($OpenSCAD)" }
elseif ($Check) { Miss "OpenSCAD" }
else {
  if (-not (Winget-Install 'OpenSCAD.OpenSCAD.Nightly' 'OpenSCAD (nightly)')) { Winget-Install 'OpenSCAD.OpenSCAD' 'OpenSCAD' | Out-Null }
  $OpenSCAD = Find-OpenSCAD
  if ($OpenSCAD) { Done "OpenSCAD ($OpenSCAD)" } else { Miss "OpenSCAD: download the development snapshot from https://openscad.org/downloads.html#snapshots, install it, then run the install again" }
}
if ($OpenSCAD -and -not $Check) {
  # Live preview while the AI edits the file: reload on save, show the Customizer and the editor.
  $k = 'HKCU:\Software\OpenSCAD\OpenSCAD'
  New-Item -Force "$k\design" | Out-Null; Set-ItemProperty "$k\design" -Name 'autoReload' -Value 'true'
  New-Item -Force "$k\view" | Out-Null; Set-ItemProperty "$k\view" -Name 'hideCustomizer' -Value 'false'; Set-ItemProperty "$k\view" -Name 'hideEditor' -Value 'false'
  New-Item -Force "$k\launcher" | Out-Null; Set-ItemProperty "$k\launcher" -Name 'showOnStartup' -Value 'false'
  Ok "OpenSCAD preferences (automatic reload, Customizer, editor)"
}

# ---------- 5. BOSL2 ----------
$LibDir = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'OpenSCAD\libraries'
if (Test-Path (Join-Path $LibDir 'BOSL2\std.scad')) { Ok "BOSL2 library"; if (-not $Check) { git -C (Join-Path $LibDir 'BOSL2') pull -q *> $null } }
elseif ($Check) { Miss "BOSL2 library" }
else {
  New-Item -ItemType Directory -Force $LibDir | Out-Null
  git clone -q --depth 1 https://github.com/BelfrySCAD/BOSL2.git (Join-Path $LibDir 'BOSL2')
  if ($LASTEXITCODE -eq 0) { Done "BOSL2 library" } else { Miss "BOSL2: git clone https://github.com/BelfrySCAD/BOSL2.git `"$LibDir\BOSL2`"" }
}

# ---------- 6. Python environment ----------
$Venv = Join-Path $ElkanaHome 'venv'
$VPy = Join-Path $Venv 'Scripts\python.exe'
$venvOk = $false
if (Test-Path $VPy) { & $VPy -c "import manifold3d, trimesh, numpy, matplotlib, cv2, skimage" 2>$null; $venvOk = ($LASTEXITCODE -eq 0) }
if ($venvOk) { Ok "Python environment ($Venv)" }
elseif ($Check) { Miss "Python environment" }
elseif ($Py) {
  $exe = $Py[0]; $pyArgs = @($Py | Select-Object -Skip 1)
  & $exe @pyArgs -m venv $Venv
  & $VPy -m pip install -q --upgrade pip
  & $VPy -m pip install -q manifold3d trimesh numpy matplotlib scipy opencv-python-headless scikit-image
  if ($LASTEXITCODE -eq 0) { Done "Python environment (manifold3d, trimesh, matplotlib)" } else { Miss "Python packages: `"$VPy`" -m pip install manifold3d trimesh numpy matplotlib scipy opencv-python-headless scikit-image" }
}

# ---------- 7. Tools + templates ----------
if (-not $Check) {
  New-Item -ItemType Directory -Force (Join-Path $ElkanaHome 'tools'), (Join-Path $ElkanaHome 'templates') | Out-Null
  Copy-Item -Force (Join-Path $SkillDir 'tools\*.py') (Join-Path $ElkanaHome 'tools')
  Copy-Item -Force (Join-Path $SkillDir 'templates\*') (Join-Path $ElkanaHome 'templates')
  Done "tools -> $ElkanaHome\tools"
} elseif (Test-Path (Join-Path $ElkanaHome 'tools\scad.py')) { Ok "tools" } else { Miss "tools" }

# ---------- 7b. Blender (sculpts clickers) + uv + the MCP for Blender add-on ----------
function Have-Blender {
  $roots = @($env:ProgramFiles, $env:LOCALAPPDATA, (Join-Path $env:LOCALAPPDATA 'Programs')) | Where-Object { $_ }
  foreach ($r in $roots) { if (Get-ChildItem -Path (Join-Path $r 'Blender Foundation\Blender*\blender.exe') -ErrorAction SilentlyContinue) { return $true } }
  return (Have 'blender')
}
if (-not $Check -and -not (Have-Blender)) {
  if (Winget-Install 'BlenderFoundation.Blender' 'Blender') { Done "Blender (winget)" }
}
$UvxHome = Join-Path $env:USERPROFILE '.local\bin\uvx.exe'
if (-not $Check -and -not (Have 'uvx') -and -not (Test-Path $UvxHome)) {
  if (Winget-Install 'astral-sh.uv' 'uv') { Refresh-Path; Done "uv (winget)" }
}
if (Test-Path $VPy) {
  $bargs = @((Join-Path $SkillDir 'scripts\setup_blender.py'), '--elkana-home', $ElkanaHome)
  if ($Check) { $bargs += '--check' }
  & $VPy @bargs
  if ($LASTEXITCODE -ne 0) { $script:Missing += "Blender: see the Blender lines above" }
} else { Miss "Blender setup (needs the Python environment first)" }

# ---------- 8. Layerling ----------
function Responds { try { Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 "$Url/" | Out-Null; $true } catch { $false } }
$LDir = $null
foreach ($d in @($env:LAYERLING_DIR, (Join-Path $env:USERPROFILE 'layerling'))) {
  if ($d -and (Test-Path (Join-Path $d 'scripts\layerling-mcp-server.mjs'))) { $LDir = $d; break }
}
$TokenFile = Join-Path $ElkanaHome 'layerling-token'
$Startup = [Environment]::GetFolderPath('Startup')
$ServerVbs = Join-Path $Bin 'layerling-server.vbs'

if ($LDir -and (Responds)) { Ok "Layerling running at $Url (source: $LDir)" }
elseif ($Check) { if ($LDir) { Miss "Layerling is installed at $LDir but not running" } else { Miss "Layerling" } }
elseif (-not $Node -or -not (Have 'git')) { Miss "Layerling (needs Git and Node.js first)" }
else {
  if (-not $LDir) {
    $LDir = Join-Path $env:USERPROFILE 'layerling'
    Write-Host "        downloading Layerling into $LDir ..."
    git clone -q https://github.com/henmedia/layerling.git $LDir
    if ($LASTEXITCODE -ne 0) { Miss "Layerling download failed: git clone https://github.com/henmedia/layerling.git `"$LDir`""; $LDir = $null }
  }
  if ($LDir) {
    Push-Location $LDir
    Write-Host "        installing Layerling's packages (a few minutes) ..."
    npm install --no-audit --no-fund *> $null
    $Mode = 'dev'
    if (-not $Dev) {
      Write-Host "        building Layerling (a few minutes) ..."
      npm run build *> (Join-Path $ElkanaHome 'layerling-build.log')
      if ($LASTEXITCODE -eq 0) { $Mode = 'start' } else { Warn "production build failed (log: $ElkanaHome\layerling-build.log) - using the dev server instead" }
    }
    Pop-Location
    if (-not (Test-Path $TokenFile) -or -not (Get-Content $TokenFile -ErrorAction SilentlyContinue)) {
      $bytes = New-Object byte[] 24; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
      [IO.File]::WriteAllText($TokenFile, (($bytes | ForEach-Object { $_.ToString('x2') }) -join ''))
    }
    $cmd = @"
@echo off
rem Starts the local Layerling server (run hidden at login by layerling-server.vbs).
cd /d "$LDir"
set PORT=$Port
set HOSTNAME=127.0.0.1
set NEXT_TELEMETRY_DISABLED=1
set LAYERLING_MCP_REMOTE=true
set /p LAYERLING_MCP_TOKEN=<"$TokenFile"
"$Node" node_modules\next\dist\bin\next $Mode apps/web -p $Port -H 127.0.0.1 >> "$ElkanaHome\layerling-server.log" 2>&1
"@
    Set-Content -Encoding ASCII (Join-Path $Bin 'layerling-server.cmd') $cmd
    Set-Content -Encoding ASCII $ServerVbs "CreateObject(`"WScript.Shell`").Run `"cmd /c `"`"$Bin\layerling-server.cmd`"`"`", 0, False"
    # Start at login: a shortcut in the Startup folder runs the server hidden.
    $ws = New-Object -ComObject WScript.Shell
    $sc = $ws.CreateShortcut((Join-Path $Startup 'Layerling server.lnk'))
    $sc.TargetPath = "$env:WINDIR\System32\wscript.exe"; $sc.Arguments = "`"$ServerVbs`""; $sc.Save()
    Start-Process "$env:WINDIR\System32\wscript.exe" "`"$ServerVbs`""
    Write-Host "        starting Layerling ..."
    for ($i = 0; $i -lt 90 -and -not (Responds); $i++) { Start-Sleep 2 }
    if (Responds) { Done "Layerling installed ($Mode mode), starts at login, $Url" } else { Miss "Layerling did not start; see $ElkanaHome\layerling-server.log" }
  }
}

# Launcher: "Layerling" in the Start menu and on the desktop, opening it in its own Edge/Chrome window.
$AppVbs = Join-Path $Bin 'layerling-app.vbs'
$StartMenu = Join-Path ([Environment]::GetFolderPath('Programs')) 'Layerling.lnk'
if ($Check) {
  if (Test-Path $StartMenu) { Ok "Layerling app shortcut" } else { Miss "Layerling app shortcut" }
}
elseif ($LDir) {
  # Retain the previous browser order so projects stay in the same browser profile.
  $preferred = 'edge'
  $fallback = 'chrome'
  if ((Test-Path $AppVbs) -and (Select-String -LiteralPath $AppVbs -Pattern '^If fs\.FileExists\(chrome\) Then' -Quiet)) {
    $preferred = 'chrome'
    $fallback = 'edge'
  }
  $vbs = @"
' Opens the local Layerling in its own window; starts the server first if it isn't running.
Function IsUp()
  On Error Resume Next
  Dim h: Set h = CreateObject("MSXML2.XMLHTTP")
  h.Open "GET", "$Url/", False: h.Send
  IsUp = (Err.Number = 0 And h.Status > 0)
End Function
Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
If Not IsUp() Then
  sh.Run "wscript.exe ""$ServerVbs""", 0, False
  For i = 1 To 120
    If IsUp() Then Exit For
    WScript.Sleep 500
  Next
End If
target = "$Url/"
If WScript.Arguments.Count > 0 Then target = target & WScript.Arguments(0)
chrome = sh.ExpandEnvironmentStrings("%ProgramFiles%") & "\Google\Chrome\Application\chrome.exe"
edge = sh.ExpandEnvironmentStrings("%ProgramFiles(x86)%") & "\Microsoft\Edge\Application\msedge.exe"
If fs.FileExists($preferred) Then
  sh.Run Chr(34) & $preferred & Chr(34) & " --app=" & Chr(34) & target & Chr(34), 1, False
ElseIf fs.FileExists($fallback) Then
  sh.Run Chr(34) & $fallback & Chr(34) & " --app=" & Chr(34) & target & Chr(34), 1, False
Else
  sh.Run """" & target & """", 1, False
End If
"@
  Set-Content -Encoding ASCII $AppVbs $vbs
  $ws = New-Object -ComObject WScript.Shell
  foreach ($lnk in @($StartMenu, (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Layerling.lnk'))) {
    $sc = $ws.CreateShortcut($lnk); $sc.TargetPath = "$env:WINDIR\System32\wscript.exe"; $sc.Arguments = "`"$AppVbs`""
    $ico = Join-Path $LDir 'apps\web\public\favicon.ico'; if (Test-Path $ico) { $sc.IconLocation = $ico }
    $sc.Save()
  }
  Done "Layerling app (Start menu + desktop)"
}

# ---------- 9. MCP connector launcher (used by every AI app) ----------
$Wrap = Join-Path $Bin 'layerling-mcp.cmd'
if ($LDir -and -not $Check -and (Test-Path $VPy)) {
  $w = @"
@echo off
rem Starts Layerling's MCP server for an AI client (Claude Code, Codex). The token stays in a private file.
set LAYERLING_URL=$Url
if exist "$TokenFile" set /p LAYERLING_MCP_TOKEN=<"$TokenFile"
set LAYERLING_MCP_OPEN_EDITOR=0
"$VPy" "$ElkanaHome\tools\layerling_mcp.py" "$Node" "$LDir\scripts\layerling-mcp-server.mjs"
"@
  Set-Content -Encoding ASCII $Wrap $w
  Done "MCP launcher $Wrap"
}
# ---------- 10. The skill + the connector in every AI app (Claude, Codex, Cursor, Gemini, VS Code, ...) ----------
$RPy = @(if (Test-Path $VPy) { $VPy } elseif ($Py) { $Py })
if ($RPy) {
  $rargs = @($RPy | Select-Object -Skip 1) + @((Join-Path $SkillDir 'scripts\register_clients.py'), '--skill', $SkillDir)
  if ($Check) { $rargs += '--check' }
  if ($LDir) { $rargs += @('--layerling-dir', $LDir, '--wrap', $Wrap) }
  & $RPy[0] @rargs
  if ($LASTEXITCODE -ne 0) { Miss "AI apps: see the lines above" }
} else { Miss "AI apps: needs Python first" }

# ---------- 11. Bambu Studio (optional) ----------
$Bambu = "$env:ProgramFiles\Bambu Studio\bambu-studio.exe"
if (Test-Path $Bambu) { Ok "Bambu Studio (slicing estimates)" } else { $Bambu = ''; Skip "Bambu Studio not found (optional: only for print-time / gram estimates on Bambu printers)" }

# ---------- 12. Settings file ----------
if (-not $Check -and (Test-Path $VPy)) {
  $cfgTool = Join-Path $ElkanaHome 'tools\elkana_config.py'
  & $VPy $cfgTool set-paths "openscad=$OpenSCAD" "layerling_dir=$LDir" "layerling_url=$Url" "layerling_mcp=$Wrap" `
    "layerling_token_file=$TokenFile" "python=$VPy" "tools=$ElkanaHome\tools" "templates=$ElkanaHome\templates" `
    "bambu_studio=$Bambu" "skill=$env:USERPROFILE\.claude\skills\elkana-generate" | Out-Null
  Done "settings $ElkanaHome\config.json"
  $ws = & $VPy -c "import sys; sys.path.insert(0, sys.argv[1]); import elkana_config as c; print(c.CFG['workspace'])" (Join-Path $ElkanaHome 'tools')
  New-Item -ItemType Directory -Force (Join-Path $ws 'designs') | Out-Null; Ok "workspace $ws"
}
$configured = $false
if (Test-Path $VPy) { & $VPy -c "import json,sys; sys.exit(0 if json.load(open(sys.argv[1])).get('configured') else 1)" (Join-Path $ElkanaHome 'config.json') 2>$null; $configured = ($LASTEXITCODE -eq 0) }
if ($configured) { Ok "printer settings" } else { Warn "printer settings not asked yet (the AI asks them next: printer, nozzle, bed, materials)" }

Write-Host ""
if ($script:Missing.Count -eq 0) { Write-Host "READY"; exit 0 }
Write-Host "STILL TO DO ($($script:Missing.Count)):"
foreach ($m in $script:Missing) { Write-Host " - $m" }
exit 2
