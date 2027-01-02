# SPDX-License-Identifier: Apache-2.0
# DERPYBase installer for Windows. No admin rights, no preinstalled Python needed.
#
#   irm https://raw.githubusercontent.com/Free-William/Derpybase/master/installer/install.ps1 | iex
#
# Options, when run as a file (powershell -ExecutionPolicy Bypass -File install.ps1 ...), or as environment
# variables before `irm | iex`:
#   -Yes            ($env:DERPY_YES=1)        take the defaults, ask nothing
#   -Quick          ($env:DERPY_QUICK=1)      Grandma Gate quick mode: at most 2 questions, safe defaults
#   -Core           ($env:DERPY_CORE=1)       standard library only
#   -Postgres       ($env:DERPY_WITH='postgres')  add a private local PostgreSQL (pgserver, Apache-2.0)
#   -With postgres  ($env:DERPY_WITH='postgres')   add a private local PostgreSQL (pgserver, Apache-2.0)
#   -Ref REF        ($env:DERPY_REF)          a branch or tag (default: master)
#   -Source DIR     ($env:DERPY_SOURCE)       install from a folder you already have
#   -NoOpen         ($env:DERPY_NO_OPEN=1)    don't open Derpy Home at the end
# Folders: $env:DERPY_HOME (default %LOCALAPPDATA%\DERPYBase), $env:DERPY_WORK (default %USERPROFILE%\DERPYBase)
#   $env:DERPY_AUTO_UPDATE=1   let it update itself from GitHub (asked at install; default no)
#   $env:DERPY_WAKE=1          let its five-minute check wake your AI helpers' command lines (asked at install; default no)
# Same six steps as install.sh: uv, a private Python 3.12, DERPYBase's files, licence-checked packages, `derpy`, AI helpers.
param(
  [switch]$Yes, [switch]$Quick, [switch]$Core, [switch]$Postgres, [string[]]$With = @(), [string]$Ref = "", [string]$Source = "", [switch]$NoOpen, [switch]$NoPostgres
)
$ErrorActionPreference = "Continue"   # native tools write progress to stderr; every step checks its own result
$ProgressPreference = "SilentlyContinue"   # Invoke-WebRequest is many times faster without the progress bar
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

$Repo  = "Free-William/Derpybase"
if (-not $Ref)    { $Ref = if ($env:DERPY_REF) { $env:DERPY_REF } else { "master" } }
# AG-P0-7a (audit3): a ref is a branch, tag or commit of $Repo, never a path or an option. codeload normalises ..
# segments, so -Ref ../../other/repo/zip/x would download another repository. Checked before anything runs.
# The same rule as derpy.py ref_ok(): \A and \z, since $ would let a trailing newline through.
if ($Ref -notmatch '\A[A-Za-z0-9][A-Za-z0-9._-]*(/[A-Za-z0-9][A-Za-z0-9._-]*)*\z' -or $Ref -match '\.\.' -or ($Ref -split '/' | Where-Object { $_.EndsWith(".") -or $_.ToLowerInvariant().EndsWith(".lock") })) {
  throw "-Ref: a branch, tag or commit of $Repo (letters, digits, . _ - /; no .., no leading - . or /)"   # throw, not exit: under irm | iex, exit would close the person's window
}
if (-not $Source -and $env:DERPY_SOURCE) { $Source = $env:DERPY_SOURCE }
if ($env:DERPY_YES)     { $Yes = $true }
if ($env:DERPY_QUICK)   { $Quick = $true }
if ($env:DERPY_CORE)    { $Core = $true }
if ($env:DERPY_NO_OPEN) { $NoOpen = $true }
if ($Postgres)          { $With += "postgres" }
if ($env:DERPY_WITH)    { $With += $env:DERPY_WITH }
# An AI agent's shell, or anything without a person typing: ask nothing, and start Derpy Home in the background
# at the end instead of holding this shell open (Habitat 1000, the Grandma Gate).
$Agent = [bool]$env:DERPY_AGENT
foreach ($v in "CLAUDECODE", "CODEX_SANDBOX", "CODEX_SANDBOX_NETWORK_DISABLED", "GEMINI_CLI", "ANTIGRAVITY_AGENT", "CURSOR_AGENT") {
  if ([Environment]::GetEnvironmentVariable($v)) { $Agent = $true }
}
try { if ([Console]::IsInputRedirected) { $Agent = $true } } catch { }
if ($Agent) { $Yes = $true }
$With = @($With | ForEach-Object { $_ -split '[ ,]+' } | Where-Object { $_ })
$DHome = if ($env:DERPY_HOME) { $env:DERPY_HOME } else { Join-Path $env:LOCALAPPDATA "DERPYBase" }
$Work  = if ($env:DERPY_WORK) { $env:DERPY_WORK } else { Join-Path $env:USERPROFILE "DERPYBase" }
$Bin   = Join-Path $DHome "bin"
# AG-P1-13a / CG-03 parity with install.sh: refuse folder names holding cmd/PowerShell/control metacharacters
foreach ($pair in @(@("DERPY_HOME", $DHome), @("DERPY_WORK", $Work), @("DERPY_BIN", $Bin))) {
  if ($pair[1] -match '[&"%^|<>`\r\n]') {
    throw "$($pair[0]): folder path cannot contain cmd/shell metacharacters or line breaks"
  }
}

function Say($t, $c = "Gray") { Write-Host $t -ForegroundColor $c }
function Step($n, $t) { Write-Host ""; Write-Host "$n " -ForegroundColor DarkYellow -NoNewline; Write-Host $t }
function Ok($t) { Write-Host "  " -NoNewline; Write-Host ([char]0x2713) -ForegroundColor Green -NoNewline; Write-Host " $t" }
function Note($t) { Write-Host "  $t" -ForegroundColor DarkGray }
function Die($t) {
  Write-Host ""; Write-Host "  x $t" -ForegroundColor Red
  Write-Host "  Fix what it says and run me again; it picks up where it stopped. 'derpy uninstall', or deleting $DHome, undoes it." -ForegroundColor DarkGray
  throw "DERPYBase install stopped: $t"
}
# When Windows refuses to START a program (Smart App Control, an unsigned or damaged file), PowerShell writes an
# error, carries on, and leaves $LASTEXITCODE at the last program's value: a stale 0 that reads as success (Habitat
# 493). So every native call below runs after Arm, and a step counts only if the program really ran and returned 0.
function Arm { $global:LASTEXITCODE = -1 }
function Ran { return ($global:LASTEXITCODE -eq 0) }
function Ask($q, $default) {
  if ($Yes -or -not [Environment]::UserInteractive -or $env:CI) { return $default }
  $hint = if ($default) { "Y/n" } else { "y/N" }
  $r = ((Read-Host "  ? $q [$hint]") + "").Trim()
  if (-not $r) { return $default }
  return $r -match '^(y|yes)$'
}

Write-Host ""
Write-Host "      /\_/\" -ForegroundColor DarkYellow
Write-Host "     ( o.O )   " -ForegroundColor DarkYellow -NoNewline; Write-Host "DERPYBase installer" -ForegroundColor White
Write-Host "      > ^ <    " -ForegroundColor DarkYellow -NoNewline; Write-Host "every fact is a row (even the derpy ones)" -ForegroundColor DarkGray
Write-Host "     /|||||\" -ForegroundColor DarkYellow
Write-Host ""
Say "  This puts DERPYBase in $DHome, your files in $Work,"
Say "  and a 'derpy' command on your PATH. No admin rights. Nothing leaves your computer"
Say "  except the downloads listed below."
Note "Windows $([Environment]::OSVersion.Version) on $env:PROCESSOR_ARCHITECTURE"

# ---------------------------------------------------------------------------------- choices
# Nothing runs on its own unless the person says yes. A fresh install defaults to no; a reinstall keeps what this
# computer already does (a copy from before this question had both on). DERPY_AUTO_UPDATE / DERPY_WAKE answer
# for an install with nobody at the keyboard.
$curCfg = Join-Path $DHome "config.json"
$cfg = @{}
$curUpd = $false; $curWake = $false; $curPg = $false
if (Test-Path -LiteralPath $curCfg) {
  try {
    $raw = [IO.File]::ReadAllText($curCfg)
    if (-not $raw.TrimStart().StartsWith("{")) { throw "expected an object" }
    $saved = ConvertFrom-Json -InputObject $raw -ErrorAction Stop
    $saved.PSObject.Properties | ForEach-Object { $cfg[$_.Name] = $_.Value }
  } catch { Die "cannot read the existing choices in config.json ($curCfg); move it aside and run me again" }
  # Keep the legacy default only for absent keys. A present value must be boolean true.
  $curUpd = -not $cfg.ContainsKey("auto_update") -or ($cfg.auto_update -is [bool] -and $cfg.auto_update)
  $curWake = -not $cfg.ContainsKey("wake_by_timer") -or ($cfg.wake_by_timer -is [bool] -and $cfg.wake_by_timer)
  $curPg = $cfg.ContainsKey("extras") -and ($cfg["extras"] -contains "postgres")
  if (-not $env:DERPY_WORK -and $cfg.ContainsKey("work") -and ($cfg["work"] -is [string]) -and $cfg["work"].Trim()) {
    $Work = $cfg["work"]
    if ($Work -match '[&"%^|<>`\r\n]') {
      Die "DERPY_WORK in config.json ($curCfg) cannot contain cmd/shell metacharacters or line breaks; move it aside and run me again"
    }
  }
}
$Extras = @()
if (-not $With) { $With = @() }
if (-not $Core) { if (Ask "Add the data tools (DuckDB, Arrow/Parquet, Excel, dlt; about 150 MB)?" $true) { $Extras += "everything" } }
if ($With -contains "postgres") { $Extras += "postgres" }
elseif (-not $NoPostgres -and -not $Quick -and (Ask "Add a private local PostgreSQL for the Tableau demo (about 60 MB)?" $curPg)) { $Extras += "postgres" }
elseif (-not $NoPostgres -and $Quick -and $curPg) { $Extras += "postgres" }
foreach ($w in $With) { if ($w -notin @("everything", "postgres")) { Die "unknown -With $w (choose: everything, postgres)" }; if ($w -notin $Extras) { $Extras += $w } }
function Pick($envValue, $q, $default) {
  if ($envValue -match '^(1|y|yes|true)$') { return $true }
  if ($envValue -match '^(0|n|no|false)$') { return $false }
  if ($Quick) { return $default }
  return (Ask $q $default)
}
$Upd = Pick $env:DERPY_AUTO_UPDATE "Keep DERPYBase up to date by itself? (a check every five minutes; it updates from GitHub every six hours)" $curUpd
$Wake = Pick $env:DERPY_WAKE "Let that check wake your AI helpers' command lines (Claude Code, Codex and others) when there's work for them?" $curWake

New-Item -ItemType Directory -Force -Path $DHome, $Bin | Out-Null
Set-Content -LiteralPath (Join-Path $DHome ".derpybase-home") -Value "DERPYBase home: derpy uninstall may delete this folder" -Encoding ASCII

# ---------------------------------------------------------------------------------- 1. uv
Step "1." "uv, the Python manager (check: it runs)"
$UvPin = "0.13.17"   # also in install.sh: uv 0.14.0 (12-17) cannot rename into its cache on WSL 1
$env:UV_CACHE_DIR = Join-Path $DHome "cache"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $DHome "python"
$env:UV_NO_CONFIG = "1"
$Uv = (Get-Command uv -ErrorAction SilentlyContinue).Source
if (-not $Uv -and (Test-Path -LiteralPath (Join-Path $Bin "uv.exe"))) { $Uv = Join-Path $Bin "uv.exe" }
if ($Uv) { Arm; $uvv = & $Uv --version; if (-not (Ran)) { Die "Windows couldn't start uv ($Uv)" }; Ok "using uv: $uvv" }
else {
  Note "downloading uv from astral.sh (MIT or Apache-2.0)"
  $env:UV_INSTALL_DIR = $Bin; $env:UV_NO_MODIFY_PATH = "1"; $env:INSTALLER_NO_MODIFY_PATH = "1"
  try { $script = Invoke-RestMethod "https://astral.sh/uv/$UvPin/install.ps1" -ErrorAction Stop } catch { Die "couldn't download uv (are you online?)" }
  # uv's installer refuses to run under Windows' default Restricted policy. Allow scripts for this PowerShell window
  # only (Scope Process): nothing on the computer changes, and it ends when the window closes.
  $policy = Get-ExecutionPolicy
  if (@("Unrestricted", "RemoteSigned", "Bypass") -notcontains "$policy") {
    try { Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force -ErrorAction Stop; Note "allowed scripts for this window only (was $policy)" }
    catch { Die "Windows won't allow scripts here, even for this window (policy $policy, set by your organization?)" }
  }
  try { & ([scriptblock]::Create($script)) | Out-Null } catch { Die "uv's installer failed: $_" }
  $Uv = Join-Path $Bin "uv.exe"
  if (-not (Test-Path -LiteralPath $Uv)) { Die "uv didn't land in $Bin" }
  Arm; $uvv = & $Uv --version; if (-not (Ran)) { Die "Windows couldn't start uv ($Uv)" }
  Ok "$uvv"
}

# ---------------------------------------------------------------------------------- 2. Python
Step "2." "a private Python 3.12 (check: it imports sqlite3)"
$Venv = Join-Path $DHome "venv"
$Py = Join-Path $Venv "Scripts\python.exe"
function PyRuns { Arm; & $Py -c "import sqlite3, sys; assert sys.version_info >= (3, 9)"; return (Ran) }
if (-not (Test-Path -LiteralPath $Py)) {
  Arm; & $Uv venv --quiet --python 3.12 --managed-python $Venv 2>$null
  if (-not (Ran)) { Arm; & $Uv venv --quiet --python 3.12 $Venv; if (-not (Ran)) { Die "couldn't set up Python 3.12" } }
}
if (-not (PyRuns)) {
  # uv's own Python is unsigned, and Smart App Control blocks it with no "run anyway". Leave that protection on;
  # try a signed Python that is already installed (python.org's builds are signed), and check it really runs.
  Note "Windows didn't run the Python uv downloaded (Smart App Control blocks unsigned programs; leave it on)."
  Note "trying a Python 3.12 that's already installed on this computer instead"
  Remove-Item -LiteralPath $Venv -Recurse -Force -ErrorAction SilentlyContinue
  Arm; & $Uv venv --quiet --python 3.12 --no-managed-python $Venv 2>$null
  if (-not ((Ran) -and (PyRuns))) {
    Remove-Item -LiteralPath $Venv -Recurse -Force -ErrorAction SilentlyContinue
    Die ("Windows blocked the Python that uv downloaded, and no signed Python 3.12 was found. Keep Smart App Control on: " +
         "install Python 3.12 from https://www.python.org/downloads/windows/ (its builds are signed), then run me again")
  }
}
Arm; $pyv = & $Py -c 'import platform; print(platform.python_version())'
if (-not (Ran)) { Die "the Python in $Venv is broken; delete $DHome and run me again" }
Ok "Python $pyv"

# ---------------------------------------------------------------------------------- 3. files
Step "3." "DERPYBase's files (check: the kernel and the launcher are there)"
$New = Join-Path $DHome "app.new"; $App = Join-Path $DHome "app"
if (Test-Path -LiteralPath $New) { Remove-Item -LiteralPath $New -Recurse -Force }
$Commit = ""
if ($Source) {
  if (-not (Test-Path -LiteralPath (Join-Path $Source "installer\derpy.py"))) { Die "-Source $Source doesn't look like DERPYBase" }
  Note "copying from $Source"
  New-Item -ItemType Directory -Force -Path $New | Out-Null
  Get-ChildItem -Force -LiteralPath $Source | Where-Object { $_.Name -ne ".git" } | Copy-Item -Destination $New -Recurse -Force -ErrorAction Stop
  if (Test-Path -LiteralPath (Join-Path $Source "installer\COMMIT")) { $Commit = (Get-Content -LiteralPath (Join-Path $Source "installer\COMMIT") -Raw).Trim() }
  elseif ((Test-Path -LiteralPath (Join-Path $Source ".git")) -and (Get-Command git -ErrorAction SilentlyContinue)) { $Commit = (git -C $Source rev-parse HEAD 2>$null) }
  $Ref = if ($env:DERPY_REF_LABEL) { $env:DERPY_REF_LABEL } else { "local copy" }
} else {
  Note "downloading $Repo @ $Ref (about 60 MB)"
  $zip = Join-Path $DHome "app.zip"; $tmp = Join-Path $DHome "app.unzip"
  try { Invoke-WebRequest -UseBasicParsing "https://codeload.github.com/$Repo/zip/$Ref" -OutFile $zip -ErrorAction Stop } catch { Die "couldn't download $Repo @ $Ref" }
  if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
  try { Expand-Archive -Path $zip -DestinationPath $tmp -Force -ErrorAction Stop } catch { Die "the download was damaged; run me again" }
  $inner = Get-ChildItem -LiteralPath $tmp | Select-Object -First 1
  Move-Item $inner.FullName $New -ErrorAction Stop
  Remove-Item -LiteralPath $tmp, $zip -Recurse -Force
  try { $Commit = (Invoke-RestMethod "https://api.github.com/repos/$Repo/commits/$Ref" -ErrorAction Stop).sha } catch { }
}
if (-not ((Test-Path -LiteralPath (Join-Path $New "installer\derpy.py")) -and (Test-Path -LiteralPath (Join-Path $New "kernel")))) { Die "the files are incomplete" }
$Old = Join-Path $DHome "app.old"
if (Test-Path -LiteralPath $Old) { Remove-Item -LiteralPath $Old -Recurse -Force -ErrorAction SilentlyContinue }
if (Test-Path -LiteralPath $App) {
  if ($cfg.ContainsKey("home_pid") -and $cfg["home_pid"]) {
    # A saved PID can be reused. Only close this installation's Home.
    $homeId = [int]$cfg["home_pid"]
    # derpy.cmd passes bin\..\ literally. With no subcommand derpy.py opens Home.
    $rootPath = [IO.Path]::GetFullPath($DHome).TrimEnd('\')
    $homePattern = '^\s*(?:"(?:[^"]*\\)?pythonw?\.exe"|(?:[^\s"]*\\)?pythonw?(?:\.exe)?)\s+"?{0}\\(?:bin\\\.\.\\)?app\\installer\\derpy\.py"?(?:\s+home(?:\s|$)|\s*$)' -f [regex]::Escape($rootPath)
    $homeProcess = Get-Process -Id $homeId -ErrorAction SilentlyContinue
    if ($homeProcess) {
      try {
        # Keep the same process object and handle from identification through exit.
        $null = $homeProcess.Handle
        $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $homeId" -ErrorAction Stop
        if ($proc -and -not $proc.CommandLine) { Die "Could not identify the saved Home process. Close Home and try again." }
        if ($proc -and $proc.CommandLine -match $homePattern) {
          Stop-Process -InputObject $homeProcess -Force -ErrorAction Stop
          if (-not $homeProcess.WaitForExit(5000)) { Die "Derpy Home is still running. Close it and try again." }
        }
      } catch {
        # A concurrent clean exit is fine. Keep failures for a process still present.
        if (Get-Process -Id $homeId -ErrorAction SilentlyContinue) { throw }
      } finally {
        $homeProcess.Dispose()
      }
    }
    $cfg.Remove("home_pid") | Out-Null
  }
  if ((Test-Path -LiteralPath (Join-Path $Work "postgres-data\PG_VERSION")) -and (Test-Path -LiteralPath (Join-Path $App "installer\derpy.py"))) {
    try { & $Py (Join-Path $App "installer\derpy.py") postgres stop 2>$null | Out-Null } catch { }
  }
  try { Rename-Item $App "app.old" -ErrorAction Stop } catch { Die "DERPYBase's files are in use (is Derpy Home open? close it) and couldn't be replaced" }
}
Move-Item $New $App -ErrorAction Stop
if (Test-Path -LiteralPath $Old) { Remove-Item -LiteralPath $Old -Recurse -Force -ErrorAction SilentlyContinue }
$short = if ($Commit) { "@ $($Commit.Substring(0, 7)) " } else { "" }
Ok "DERPYBase $($short)in $App"

# ---------------------------------------------------------------------------------- 4. packages
$label = if ($Extras.Count) { $Extras -join " " } else { "none, standard library only" }
Step "4." "packages: $label (check: every one is licence-cleared)"
Arm; $Pkgs = & $Py (Join-Path $App "installer\extras.py") @Extras
if (-not (Ran)) { Die "a package failed the licence check (see above)" }
if ($Pkgs) {
  Note "installing $Pkgs"
  Arm; & $Uv pip install --quiet --python $Py @($Pkgs -split ' ')
  if (-not (Ran)) { Die "couldn't install $Pkgs" }
  Arm; & $Py (Join-Path $App "installer\extras.py") --verify @Extras
  if (-not (Ran)) { Die "a package installed but doesn't import" }
  # The licence rule, on this computer: every installed distribution, dependencies included.
  Arm; $scan = & $Py (Join-Path $App "installer\extras.py") --scan 2>&1
  $scanCode = $global:LASTEXITCODE
  $scan | Set-Content -LiteralPath (Join-Path $DHome "licences.txt") -Encoding ASCII
  if ($scanCode -ne 0) { $scan | Where-Object { "$_" -like "refused*" -or "$_" -like "unknown*" } | ForEach-Object { Write-Host "    $_" }; Die "an installed package has a licence DERPYBase never installs, or none it states (above)" }
  Note "licence scan: $($scan | Select-Object -Last 1)"
}
Ok "$(if ($Extras.Count) { $Extras -join ' ' } else { 'core' }) ready"

# ---------------------------------------------------------------------------------- 5. derpy
Step "5." "the derpy command and your workspace (check: derpy doctor)"
# Paths come from the .cmd's own folder (%~dp0), so a user name like Jose with an accent never passes
# through an ASCII file. The workspace path is kept in config.json.
$cmd = @"
@echo off
rem DERPYBase launcher (made by the installer; derpy uninstall removes it)
set "DERPY_HOME=%~dp0.."
"%~dp0..\venv\Scripts\python.exe" "%~dp0..\app\installer\derpy.py" %*
"@
Set-Content -LiteralPath (Join-Path $Bin "derpy.cmd") -Value $cmd -Encoding ASCII
$cfgPath = $curCfg
$cfg["ref"] = $Ref; $cfg["commit"] = "$Commit"; $cfg["extras"] = @($Extras); $cfg["work"] = $Work
$cfg["auto_update"] = [bool]$Upd; $cfg["wake_by_timer"] = [bool]$Wake
# UTF-8 without a BOM (Set-Content -Encoding UTF8 adds one on Windows PowerShell 5.1)
[IO.File]::WriteAllText($cfgPath, ($cfg | ConvertTo-Json -Depth 5), (New-Object Text.UTF8Encoding($false)))
$env:DERPY_HOME = $DHome; $env:DERPY_WORK = $Work
Arm; $setupOut = & $Py (Join-Path $App "installer\derpy.py") setup 2>&1
if (-not (Ran)) { $setupOut | ForEach-Object { Write-Host "    $_" }; Die "derpy setup failed" }
Ok "workspace in $Work"

# The doctor runs before anything outside $DHome changes, so a failed install leaves no PATH entry or shortcuts.
$env:Path = "$Bin;$env:Path"
Arm; & $Py (Join-Path $App "installer\derpy.py") doctor *> (Join-Path $DHome "doctor.txt")
if (-not (Ran)) { Get-Content -LiteralPath (Join-Path $DHome "doctor.txt"); Die "derpy doctor found a problem" }
Ok "derpy doctor: all good"

# The user PATH, written through the registry so it keeps its kind: a default user PATH is REG_EXPAND_SZ with
# %USERPROFILE% entries, and [Environment]::SetEnvironmentVariable on Windows PowerShell 5.1 would store it as a
# plain string and stop them expanding.
$envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey("Environment", $true)
$userPath = $envKey.GetValue("Path", "", [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
if (-not $userPath) { $userPath = "" }
if (($userPath -split ';') -notcontains $Bin) {
  $kind = if ($envKey.GetValueNames() -contains "Path") { $envKey.GetValueKind("Path") } else { [Microsoft.Win32.RegistryValueKind]::ExpandString }
  $envKey.SetValue("Path", (($userPath.TrimEnd(';') + ";" + $Bin).TrimStart(';')), $kind)
  # tell Explorer the environment changed (clearing an unused variable broadcasts WM_SETTINGCHANGE)
  [Environment]::SetEnvironmentVariable("DERPY_PATH_REFRESH", $null, "User")
  Note "added $Bin to your PATH (new terminals pick it up)"
}
$envKey.Close()

Step "6." "your AI helpers: house rules and their command lines (check: derpy agents --wake)"
if ($Upd -or $Wake) { Note ("the five-minute check: updates {0}, waking helpers {1}" -f $(if ($Upd) { "on" } else { "off" }), $(if ($Wake) { "on" } else { "off" })) }
else { Note "nothing runs on its own: no five-minute check (derpy agents --wake on or derpy update --auto on turns one on)" }
# Nothing to answer; only sign-ins are left, on Derpy Home. A failure here doesn't stop the install, but is said (AG-P2-3).
Arm; & $Py (Join-Path $App "installer\derpy.py") agents --setup
if (-not (Ran)) { Note "the AI helpers' house rules weren't all written: derpy agents --setup tries again" }

# Start menu and desktop shortcuts: double-click to open Derpy Home
try {
  $shell = New-Object -ComObject WScript.Shell
  $icon = Join-Path $App "installer\home\derpy.ico"
  foreach ($lnkPath in @((Join-Path ([Environment]::GetFolderPath("Programs")) "DERPYBase.lnk"),
                         (Join-Path ([Environment]::GetFolderPath("Desktop")) "DERPYBase.lnk"))) {
    $l = $shell.CreateShortcut($lnkPath)
    $l.TargetPath = Join-Path $Bin "derpy.cmd"; $l.Arguments = "home"; $l.WorkingDirectory = $Work
    $l.Description = "Derpy Home: every fact is a row"
    if (Test-Path -LiteralPath $icon) { $l.IconLocation = $icon }
    $l.Save()
  }
  Note "added DERPYBase to the Start menu and your desktop"
} catch { Note "(couldn't add shortcuts: $_)" }

Write-Host ""
Write-Host "  All set!  " -ForegroundColor Green -NoNewline; Write-Host "(=^.^)/" -ForegroundColor DarkYellow
Write-Host ""
Write-Host "  derpy            open Derpy Home in your browser"
Write-Host "  derpy doctor     check everything"
Write-Host "  derpy help       every command"
Write-Host "  Or double-click DERPYBase on your desktop." -ForegroundColor DarkGray

if ($Agent -and -not $NoOpen -and -not $env:CI) {
  Write-Host ""
  Arm; & (Join-Path $Bin "derpy.cmd") start
  if (-not (Ran)) { Note "Derpy Home didn't start by itself: derpy start tries again" }
  Note "Left for a person: sign in once to each AI helper on Derpy Home (a button each). derpy connect links your computers."
  Ok "DERPYBase is installed on $env:COMPUTERNAME (derpy doctor: all good)"
} elseif (-not $NoOpen -and -not $env:CI) {
  if (Ask "Open Derpy Home now?" $true) {
    Write-Host ""; Write-Host "  This window will keep Derpy Home running. Leave it open while you use it; close it when you're done." -ForegroundColor White
    & (Join-Path $Bin "derpy.cmd") home
  }
}
