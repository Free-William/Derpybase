# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
#
# THE ONE SIGN-OFF: turn on Windows' own virtual machine feature, so BEAST can run Linux VMs (WSL 2).
#
# Why it needs you: it changes Windows itself (it adds the Virtual Machine Platform and the Windows Subsystem
# for Linux), needs an administrator, and only takes effect after a restart. Windows asks for that consent on
# purpose, and nothing in DERPYBase should get around it. Everything after this runs without you.
#
# What it doesn't do: install a Linux distribution, open a port, store a password, or restart by itself.
#
# Run it from PowerShell opened with "Run as administrator":
#   powershell -ExecutionPolicy Bypass -File modules\fleet\windows\sign-off-wsl.ps1
$ErrorActionPreference = "Stop"
$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
  [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Write-Host "Open PowerShell with 'Run as administrator' and run this again."; exit 1 }
$null = & wsl.exe --status 2>&1
if ($LASTEXITCODE -eq 0) { Write-Host "WSL is already on. Nothing to sign off."; exit 0 }
& wsl.exe --install --no-distribution
if ($LASTEXITCODE -ne 0) { Write-Host "wsl --install didn't finish (exit $LASTEXITCODE)."; exit $LASTEXITCODE }
Write-Host ""
Write-Host "Done. Restart BEAST when it suits you; then run fleet-beast.ps1 (no administrator needed)."
