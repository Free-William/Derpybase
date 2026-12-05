# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
#
# Set BEAST up as a fleet host, with no questions and no admin rights.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File modules\fleet\windows\fleet-beast.ps1
#
# What it does, in order, and what it never does:
#   1. Finds Python (the DERPYBase installer's own, else py -3, else python) and this repository.
#   2. Checks that WSL works. If Windows' virtual machine feature is off, it stops here and names the one
#      sign-off that turns it on (sign-off-wsl.ps1, which needs an administrator and a restart). Nothing else
#      in the fleet needs an administrator.
#   3. Writes fleet.json (where the bus is, who the host is) next to the fleet's disks.
#   4. Registers a scheduled task for the signed-in user, "DERPYBase fleet", that runs fleet-tick.ps1 every
#      5 minutes: one fleet tick on the bus folder the Google Drive app keeps in step (or, with -Remote, an rclone
#      pull, the tick, and a push). Re-running replaces the task.
#   It never stores a password, never changes Windows settings, and never touches a VM it didn't make.
#
# Options: -Bus <folder>: the Drive app's "Switchboard Bus" folder (found by itself on G:\My Drive if it's there)
#          -Remote <rclone remote:path>: only for a box without the Drive app  -As <member id>
#          -Every <minutes>  -NoTask (set up and check only)  -Python <path>  -Repo <path>
param(
  [string]$Bus = "",
  [string]$Remote = "",
  [string]$As = "beast-claude",
  [int]$Every = 5,
  [switch]$NoTask,
  [string]$Python = "",
  [string]$Repo = ""
)
$ErrorActionPreference = "Stop"
function Note($m) { Write-Host "  fleet: $m" }

$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Repo) { $Repo = (Resolve-Path (Join-Path $here "..\..\..")).Path }
$DHome = if ($env:DERPY_HOME) { $env:DERPY_HOME } else { Join-Path $env:LOCALAPPDATA "DERPYBase" }
$FleetHome = Join-Path $DHome "fleet"
if (-not $Bus) {   # the Drive app's synced bus folder, if this box has one; files carry their own order, so it just works
  $found = Get-PSDrive -PSProvider FileSystem | ForEach-Object { Join-Path $_.Root "My Drive\Switchboard Bus" } |
    Where-Object { Test-Path $_ } | Select-Object -First 1
  $Bus = if ($found) { $found } else { Join-Path $env:USERPROFILE "DERPYBase\switchboard-bus" }
}
Note "the bus: $Bus"
New-Item -ItemType Directory -Force -Path $FleetHome, $Bus | Out-Null

# 1. Python
if (-not $Python) {
  $cands = @((Join-Path $DHome "venv\Scripts\python.exe"))
  foreach ($c in $cands) { if (Test-Path $c) { $Python = $c; break } }
}
if (-not $Python) {
  foreach ($c in @("py", "python")) {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    if ($cmd) { $Python = $cmd.Source; break }
  }
}
if (-not $Python) { Write-Host "  fleet: no Python found. Run the DERPYBase installer first (it brings its own)."; exit 2 }
$pyArgs = @(); if ((Split-Path -Leaf $Python) -eq "py.exe") { $pyArgs = @("-3") }
Note "Python: $Python"
Note "repository: $Repo"

# 2. WSL
$wslOk = $false
try {
  $null = & wsl.exe --status 2>&1
  if ($LASTEXITCODE -eq 0) { $wslOk = $true }
} catch { }
if (-not $wslOk) {
  Write-Host ""
  Write-Host "  fleet: WSL isn't on yet. That's the one step that needs you:"
  Write-Host "    Right-click PowerShell, 'Run as administrator', then:"
  Write-Host "    powershell -ExecutionPolicy Bypass -File `"$here\sign-off-wsl.ps1`""
  Write-Host "    and restart when it says so. Then run this script again."
  exit 3
}
Note "WSL works"

# 3. fleet.json
$cfg = [ordered]@{ bus = $Bus; remote = $Remote; as = $As; home = $FleetHome; python = $Python;
                   python_args = $pyArgs; repo = $Repo }
$cfg | ConvertTo-Json | Set-Content -Encoding UTF8 (Join-Path $FleetHome "fleet.json")
Note "wrote $(Join-Path $FleetHome 'fleet.json')"

# 4. the scheduled task (the signed-in user's own: no admin, no stored password)
if ($NoTask) { Note "set up; no task registered (-NoTask)"; exit 0 }
$tick = Join-Path $here "fleet-tick.ps1"
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
  -Argument "-NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$tick`" -Config `"$(Join-Path $FleetHome 'fleet.json')`""
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $Every)
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -StartWhenAvailable -AllowStartIfOnBatteries `
  -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "DERPYBase fleet" -Action $action -Trigger $trigger -Settings $settings `
  -Description "Makes, runs and takes down the team's Linux VMs as the switchboard's rows ask (modules/fleet)" -Force | Out-Null
Note "scheduled task 'DERPYBase fleet' runs every $Every minutes"
