# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
#
# Derpy in a box, on Windows: your whole DERPYBase inside a Linux distro of its own (WSL), opened in your browser.
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File modules\fleet\windows\derpy-box.ps1            # make or start it
#   ... derpy-box.ps1 -Action url | stop | down
#
# What goes in the box stays in the box: Derpy's add-ons, Postgres, any tool you try. The box can't see your
# Windows drives or start Windows programs; your files go in and out through Derpy Home (upload, and download your
# exports). Home opens at http://127.0.0.1:8765 as usual, and only your computer can reach it.
#
# What you might be asked to do, and nothing else: turn on WSL once, if it isn't on (sign-off-wsl.ps1, as
# administrator, then a restart). No administrator after that; no Python needed on Windows.
#
# Options: -Source <folder>  install this copy of DERPYBase instead of the latest from GitHub
#          -NoTask           don't start Home by itself when you sign in   -NoOpen  don't open the browser
#          -Version 1|2      WSL version for a new box (default 2)        -Name <distro> (default DERPYBase)
#          -Residents / -NoResidents   a local model in the box, so Derpy works local-first (on by itself when this
#                            computer has 16 GB of memory or more)
param(
  [ValidateSet("up", "url", "stop", "down")][string]$Action = "up",
  [string]$Source = "",
  [switch]$NoTask,
  [switch]$NoOpen,
  [switch]$Residents,
  [switch]$NoResidents,
  [switch]$Yes,
  [int]$Version = 2,
  [string]$Name = "DERPYBase"
)
$ErrorActionPreference = "Stop"
function Say($m) { Write-Host "  box: $m" }
# AG-P1-13a: the box's name goes into wsl.exe command lines as one plain word, so it is a plain word.
if ($Name -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$') { throw "-Name: letters, digits, dot, dash and underscore only" }
# One shell word for a path from this computer (a user folder can hold a ' or a space): 'it'\''s' in sh.
function ShQ([string]$t) { "'" + ($t -replace "'", "'\''") + "'" }
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$BoxHome = Join-Path $env:LOCALAPPDATA "DERPYBase-box"
$RootfsUrl = "https://cloud-images.ubuntu.com/wsl/releases/24.04/20240423/ubuntu-noble-wsl-amd64-wsl.rootfs.tar.gz"
$RootfsSha = "8251e27ffff381a4af5f41dcb94d867de3e0d9774a9241908ab34555d99315ea"   # also in modules/fleet/images.csv
$Repo = "Free-William/Derpybase"

function Wsl([string[]]$a, [switch]$Quiet) {
  # Windows PowerShell turns a native command's stderr into an error record under 2>&1, and with
  # ErrorActionPreference Stop that throws (e.g. a missing config.json while Home isn't up yet), so judge by exit code only
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $out = & wsl.exe @a 2>&1 | ForEach-Object { "$_" } | Out-String } finally { $ErrorActionPreference = $eap }
  $out = $out -replace "`0", ""
  if ($LASTEXITCODE -ne 0 -and -not $Quiet) { throw "wsl $($a -join ' '): $out" }
  return $out
}
function B64([string]$t) { [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($t.Replace("`r", ""))) }
function Sh([string]$script, [string]$user = "root") {
  # the script goes in as base64, so no quote or space in it can be bent by Windows' argument passing
  Wsl @("-d", $Name, "-u", $user, "--", "sh", "-c", "echo $(B64 $script) | base64 -d | sh")
}
function Has-Box { (Wsl @("--list", "--quiet") -Quiet).Split([Environment]::NewLine) -contains $Name }
function Home-Url {
  $cfg = Wsl @("-d", $Name, "-u", "derpy", "--", "cat", "/home/derpy/.derpybase/config.json") -Quiet
  try { $c = $cfg | ConvertFrom-Json } catch { return "" }
  if (-not $c.home_token) { return "" }
  $port = if ($c.home_live_port) { $c.home_live_port } else { $c.home_port }
  return "http://127.0.0.1:$port/?t=$($c.home_token)"
}
function Home-Answers($u) {
  if (-not $u) { return $false }
  $t = ($u -split "t=")[1]; $p = ([uri]$u).Port
  try { $null = Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 -Headers @{ "X-Derpy-Token" = $t } "http://127.0.0.1:$p/api/status"; return $true }
  catch { return $false }
}
function Start-Home {
  Start-Process -WindowStyle Hidden wsl.exe -ArgumentList @("-d", $Name, "-u", "derpy", "--", "/usr/local/bin/derpy-start")
  for ($i = 0; $i -lt 120; $i++) {
    $u = Home-Url
    if (Home-Answers $u) { return $u }
    Start-Sleep -Seconds 2
  }
  throw "Derpy Home didn't answer inside the box within 4 minutes (try: wsl -d $Name -u derpy -- /usr/local/bin/derpy-start)"
}

$null = & wsl.exe --status 2>&1
if ($LASTEXITCODE -ne 0) {
  Write-Host ""
  Write-Host "  box: WSL isn't on yet. That's the one step that needs you:"
  Write-Host "    Right-click PowerShell, 'Run as administrator', then:"
  Write-Host "    powershell -ExecutionPolicy Bypass -File `"$here\sign-off-wsl.ps1`""
  Write-Host "    and restart when it says so. Then run this again."
  exit 3
}

if ($Action -eq "url") { $u = Home-Url; if ($u) { $u } else { Say "the box hasn't started Derpy Home yet" }; exit 0 }
if ($Action -eq "stop") {
  if (Has-Box) { Wsl @("--terminate", $Name) -Quiet | Out-Null; Say "the box is shut down; everything in it stays" }
  exit 0
}
if ($Action -eq "down") {
  if (-not $Yes) { Say "this deletes the box and everything in it (your files inside it too). Add -Yes to go ahead."; exit 2 }
  if (Has-Box) { Wsl @("--unregister", $Name) | Out-Null }
  Unregister-ScheduledTask -TaskName "DERPYBase box" -Confirm:$false -ErrorAction SilentlyContinue
  Say "the box is deleted (the downloaded image stays in $BoxHome, for next time)"
  exit 0
}

# up
if (-not (Has-Box)) {
  New-Item -ItemType Directory -Force -Path (Join-Path $BoxHome "images") | Out-Null
  $tar = Join-Path $BoxHome "images\ubuntu-noble-wsl-amd64-wsl.rootfs.tar.gz"
  if (-not (Test-Path $tar)) {
    Say "downloading Ubuntu 24.04 for the box (about 340 MB, once)"
    $ProgressPreference = "SilentlyContinue"
    Invoke-WebRequest -UseBasicParsing $RootfsUrl -OutFile "$tar.part"
    Move-Item -Force "$tar.part" $tar
  }
  $sha = (Get-FileHash -Algorithm SHA256 $tar).Hash.ToLower()
  if ($sha -ne $RootfsSha) { Remove-Item $tar; throw "the download's SHA-256 is $sha, not the pinned ${RootfsSha}: refused" }
  Say "making the box (WSL $Version)"
  Wsl @("--import", $Name, (Join-Path $BoxHome "disk"), $tar, "--version", "$Version") | Out-Null
  $conf = "[automount]`nenabled=false`nmountFsTab=false`n[interop]`nenabled=false`nappendWindowsPath=false`n[user]`ndefault=derpy`n"
  $start = "#!/bin/sh`n# Derpy Home from the installer if it finished, else from the box's own Python (Home is standard library only).`nexport DERPY_NO_BROWSER=1`nif [ -x /usr/bin/ollama ] && ! pgrep -u `"`$(id -u)`" -x ollama >/dev/null; then OLLAMA_HOST=127.0.0.1:11434 nohup /usr/bin/ollama serve > `"`$HOME/ollama.log`" 2>&1 & fi`nif [ -x `"`$HOME/.local/bin/derpy`" ]; then exec `"`$HOME/.local/bin/derpy`" home --no-open; fi`nexec python3 /opt/derpybase-src/derpybase/installer/derpy.py home --no-open`n"
  Sh "id derpy >/dev/null 2>&1 || useradd --create-home --shell /bin/bash derpy; mkdir -p /opt/derpybase-src" | Out-Null
  Sh "echo $(B64 $start) | base64 -d > /usr/local/bin/derpy-start && chmod 755 /usr/local/bin/derpy-start" | Out-Null
  if ($Source) {
    Say "copying DERPYBase from $Source into the box"
    $tgz = Join-Path $BoxHome "src.tgz"
    & tar.exe -czf $tgz --exclude=.git --exclude=__pycache__ --exclude=node_modules -C (Split-Path -Parent (Resolve-Path $Source)) -- (Split-Path -Leaf (Resolve-Path $Source))
    if ($LASTEXITCODE -ne 0) { throw "tar couldn't pack $Source" }
    # the lockdown (wsl.conf) isn't written yet, so Windows drives are still mounted and the box reads the archive there
    $inbox = (Wsl @("-d", $Name, "-u", "root", "--", "wslpath", "-a", ($tgz -replace "\\", "/"))).Trim()
    Sh ("set -e; mkdir -p /opt/derpybase-src/x; tar -xzf $(ShQ $inbox) -C /opt/derpybase-src/x; rm -rf /opt/derpybase-src/derpybase; " +
        "mv /opt/derpybase-src/x/* /opt/derpybase-src/derpybase; rmdir /opt/derpybase-src/x; chmod -R a+rX /opt/derpybase-src") | Out-Null
  } else {
    Say "fetching the latest DERPYBase from GitHub inside the box"
    Sh ("set -e; cd /opt/derpybase-src; python3 -c `"import urllib.request as u; open('src.zip', 'wb').write(" +
        "u.urlopen('https://codeload.github.com/$Repo/zip/master', timeout=300).read())`"; python3 -m zipfile -e src.zip x; " +
        "mv x/* derpybase; rm -rf x src.zip; chmod -R a+rX /opt/derpybase-src") | Out-Null
  }
  # the lockdown goes in last: Windows drives stay mounted until the box restarts with it, so the copy above can read them
  Sh "echo $(B64 $conf) | base64 -d > /etc/wsl.conf" | Out-Null
  # who we are and what we keep to (modules/handover/DERPY.md): the box's AGENTS.md and the residents' standing prompt
  Sh ("F=/opt/derpybase-src/derpybase/modules/handover/DERPY.md; if [ -f `$F ]; then mkdir -p /etc/derpy /home/derpy/DERPYBase && " +
      "cp `$F /etc/derpy/DERPY.md && cp `$F /home/derpy/DERPYBase/AGENTS.md && chown derpy: /home/derpy/DERPYBase /home/derpy/DERPYBase/AGENTS.md; fi") | Out-Null
  Wsl @("--terminate", $Name) -Quiet | Out-Null   # wsl.conf takes effect on the next start
  Say "running DERPYBase's installer inside the box (a few minutes)"
  $inst = Sh ("cd; timeout 1200 sh /opt/derpybase-src/derpybase/installer/install.sh --source /opt/derpybase-src/derpybase " +
              "--yes --no-open > /home/derpy/install.log 2>&1; echo `$?") "derpy"
  if ($inst.Trim().EndsWith("0")) { Say "installed" } else {
    Say "the installer couldn't finish (its log: /home/derpy/install.log in the box), so Home runs on the box's own Python"
    Say "the last lines of its log:"
    Write-Host (Wsl @("-d", $Name, "-u", "derpy", "--", "tail", "-n", "40", "/home/derpy/install.log") -Quiet)
  }
}

$u = Home-Url
if (-not (Home-Answers $u)) { $u = Start-Home }

# The residents: a local model in the box, so Derpy works local-first. Set up after Home is up, in the background.
$ResidentsModel = "llama3.2:3b"   # also in modules/fleet/box.py
$hostMb = [int]((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1MB)
$want = if ($NoResidents) { $false } elseif ($Residents) { $true } else { $hostMb -ge 15000 }
$hasRes = (Wsl @("-d", $Name, "-u", "derpy", "--", "sh", "-c", "test -f ~/.derpybase/residents.json && echo yes") -Quiet).Trim() -eq "yes"
# the runtime is a pinned, hashed row (modules/fleet/ollama.csv), checked with sha256sum before tar runs as root
$pin = Import-Csv (Join-Path $here "..\ollama.csv") | Where-Object { $_.arch -eq "amd64" } | Select-Object -First 1
$pinned = $pin -and $pin.url -match '^https://github\.com/ollama/ollama/releases/download/v[0-9][0-9A-Za-z.-]*/ollama-linux-amd64\.tar\.zst$' -and $pin.sha256 -match '^[0-9a-f]{64}$'
if ($want -and -not $hasRes -and -not $pinned) {
  Say "no residents this time: Ollama isn't pinned in modules/fleet/ollama.csv yet (on a computer with the internet: python modules/fleet/box.py pin-ollama VERSION)"
} elseif ($want -and -not $hasRes) {
  Say "the residents come along: $ResidentsModel, a local model, so Derpy works local-first (downloading now, in the background)"
  Sh ("set -e; if ! command -v zstd >/dev/null || ! command -v curl >/dev/null; then apt-get update -q && apt-get install -y -q zstd curl; fi; " +
      "if ! [ -x /usr/bin/ollama ]; then archive=`$(mktemp /tmp/derpy-ollama.XXXXXXXX); trap 'rm -f -- `$archive' EXIT; " +
      "curl -fsSL '$($pin.url)' -o `$archive; echo '$($pin.sha256)  '`$archive | sha256sum -c -; tar x --zstd -C /usr -f `$archive; fi") | Out-Null
  $pull = @'
for i in $(seq 1 60); do
  curl -fsS http://127.0.0.1:11434/api/version >/dev/null 2>&1 && break
  pgrep -u $(id -u) -x ollama >/dev/null || (OLLAMA_HOST=127.0.0.1:11434 nohup /usr/bin/ollama serve > ~/ollama.log 2>&1 &)
  sleep 2
done
export OLLAMA_HOST=127.0.0.1:11434
ollama pull MODEL > ~/residents.log 2>&1 || exit 1
# Ready means the customized model with its standing prompt, never the bare base (audit3 CX-05): otherwise exit with
# no residents.json, so the next run of this script ($hasRes false) sets it up again.
[ -s /etc/derpy/DERPY.md ] || { echo "no standing prompt at /etc/derpy/DERPY.md" >> ~/residents.log; exit 1; }
{ printf 'FROM %s\nPARAMETER num_ctx 8192\nSYSTEM """\n' MODEL; sed 's/"\{3,\}/"/g' /etc/derpy/DERPY.md; printf '\n"""\n'; } > ~/.derpy-Modelfile
ollama create derpy -f ~/.derpy-Modelfile >> ~/residents.log 2>&1 || exit 1
ollama show derpy --modelfile > ~/.derpy-Modelfile.active 2>> ~/residents.log || exit 1
if ! python3 - ~/.derpy-Modelfile ~/.derpy-Modelfile.active <<'READBACK'
import sys

def pair(text):
    fields = text.split(None, 1)
    if len(fields) != 2:
        sys.exit(1)
    return fields

def inspect(path):
    systems, contexts = [], []
    with open(path, encoding="utf-8") as lines:
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            command, value = pair(line)
            command = command.upper()
            if command in ("PARAMETER", "MESSAGE"):
                key, value = pair(value)
            # Consume the whole quoted value, even for directives we ignore.
            # Ollama can print a bare line, one double quote or three per side.
            if value.startswith('"'):
                delim = chr(34) * (3 if value.startswith(chr(34) * 3) else 1)
                parts = []
                rest = value[len(delim):]
                while True:
                    chunk, close, tail = rest.partition(delim)
                    # Extra quotes contiguous with a triple close belong to the value.
                    if close and len(delim) == 3:
                        chunk += tail[:len(tail) - len(tail.lstrip(chr(34)))]
                        tail = tail.lstrip(chr(34))
                    parts.append(chunk)
                    if close:
                        if tail.strip():
                            sys.exit(1)
                        break
                    rest = next(lines, None)
                    if rest is None:
                        sys.exit(1)
                value = " ".join(parts)
            if command == "SYSTEM":
                systems.append(value.split())
            elif command == "PARAMETER" and key.lower() == "num_ctx":
                contexts.append(value.strip())
    return systems, contexts

expected, _ = inspect(sys.argv[1])
actual, contexts = inspect(sys.argv[2])
if len(expected) != 1 or not expected[0] or actual != expected:
    sys.exit(1)
if not contexts or any(value != "8192" for value in contexts):
    sys.exit(1)
READBACK
then
  echo "the derpy model doesn't carry its standing prompt" >> ~/residents.log
  exit 1
fi
mkdir -p ~/.derpybase
printf '{"runtime": "ollama", "url": "http://127.0.0.1:11434", "model": "derpy", "base": "MODEL", "family": "open-models", "tier": "local-first", "preamble": "/etc/derpy/DERPY.md"}\n' > ~/.derpybase/residents.json.tmp
mv ~/.derpybase/residents.json.tmp ~/.derpybase/residents.json
'@
  $pull = $pull.Replace("MODEL", $ResidentsModel)
  Start-Process -WindowStyle Hidden wsl.exe -ArgumentList "-d $Name -u derpy -- sh -c `"echo $(B64 $pull) | base64 -d | sh`""
} elseif (-not $want -and -not $hasRes) {
  Say "no local model this time: this computer has $([int]($hostMb / 1024)) GB of memory, and the residents want 16 (add -Residents to have them anyway)"
}
if (-not $NoTask) {
  $action = New-ScheduledTaskAction -Execute "wsl.exe" -Argument "-d $Name -u derpy -- /usr/local/bin/derpy-start"
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
  Register-ScheduledTask -TaskName "DERPYBase box" -Action $action -Trigger $trigger -Settings $settings `
    -Description "Starts Derpy Home inside your DERPYBase box when you sign in (modules/fleet)" -Force | Out-Null
}
Say "Derpy Home is open at $u"
Say "only your computer can reach it. '-Action stop' shuts the box down; everything in it stays."
if (-not $NoOpen) { Start-Process $u }
