# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
#
# One pass of BEAST's fleet loop, run by the "DERPYBase fleet" scheduled task (fleet-beast.ps1 sets it up).
#   The bus is a folder the Google Drive app keeps in step (each file carries its own place in line).
#   pull: only if a remote is set (a box without the Drive app): rclone copy the bus down, plus a listing
#   tick: python fleet.py ... tick  (make, start, stop, take down; run each WSL VM's own tick through its pipe)
#   push: only with a remote: rclone copy new files up, never overwriting one (the bus is append-only)
# Writes one line per pass to fleet.log next to fleet.json.
param([Parameter(Mandatory = $true)][string]$Config)
$ErrorActionPreference = "Stop"
$c = Get-Content -Raw $Config | ConvertFrom-Json
$log = Join-Path $c.home "fleet.log"
$fleet = Join-Path $c.repo "modules\fleet\fleet.py"
$listing = Join-Path $c.home "listing.json"
try {
  $fa = @($c.python_args) + @($fleet, "--bus", $c.bus, "--as", $c.as, "--home", $c.home,
                                "--state", (Join-Path $c.home "writer-cursor.json"))
  if ($c.remote) {
    & rclone copy $c.remote $c.bus --include "*.csv" --ignore-existing 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "rclone couldn't pull the bus" }
    & rclone lsjson --metadata --files-only $c.remote 2>$null | Set-Content -Encoding UTF8 $listing
    if ($LASTEXITCODE -ne 0) { throw "rclone couldn't list the bus" }
    $fa = @($c.python_args) + @($fleet, "--bus", $c.bus, "--listing", $listing, "--as", $c.as, "--home", $c.home,
                                  "--state", (Join-Path $c.home "writer-cursor.json"))
  }
  $out = & $c.python @fa tick 2>&1 | Out-String
  if ($LASTEXITCODE -ne 0) { throw "fleet tick: $out" }
  if ($c.remote) {
    & rclone copy $c.bus $c.remote --include "*.csv" --ignore-existing 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "rclone couldn't push" }
  }
  Add-Content $log ("{0} ok {1}" -f (Get-Date -Format s), ($out -replace "\s+", " "))
} catch {
  Add-Content $log ("{0} error {1}" -f (Get-Date -Format s), $_)
  exit 1
}
