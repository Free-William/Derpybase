# Only the current user's standalone Windows Ollama, never the tray app or a service.
$ErrorActionPreference = 'Stop'
$me = [Security.Principal.WindowsIdentity]::GetCurrent()
if ((New-Object Security.Principal.WindowsPrincipal($me)).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Refuse elevated restart'
}
$exe = Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
function Listener {
    @(Get-NetTCPConnection -State Listen -LocalPort 11434 -ErrorAction SilentlyContinue |
        Where-Object LocalAddress -eq '127.0.0.1' | Select-Object -ExpandProperty OwningProcess -Unique)
}
$ids = @(Listener)
if ($ids.Count -ne 1) { throw 'Expected one loopback listener' }
$proc = Get-Process -Id $ids[0]
$null = $proc.Handle
$info = Get-CimInstance Win32_Process -Filter "ProcessId=$($proc.Id)"
$owner = Invoke-CimMethod -InputObject $info -MethodName GetOwnerSid
$command = '^\s*"?(?:' + [regex]::Escape($exe.Substring(0, $exe.Length - 4)) + '(?:\.exe)?|ollama(?:\.exe)?)"?\s+serve\s*$'
if ($owner.ReturnValue -ne 0 -or $owner.Sid -ne $me.User.Value -or
    $proc.Path -ne $exe -or $info.CommandLine -notmatch $command -or
    $proc.SessionId -ne (Get-Process -Id $PID).SessionId -or $proc.HasExited) {
    throw 'Refuse unverified Ollama process'
}
# A live parent may be the tray or serve-loop. Never compete with a supervisor
# or terminate a tree of unverified runner processes.
if (!$info.ParentProcessId -or (Get-CimInstance Win32_Process -Filter "ProcessId=$($info.ParentProcessId)")) {
    throw 'Standalone launch not established'
}
# Let the initial probes' short leases expire. Never stop a child.
$drain = [Diagnostics.Stopwatch]::StartNew()
while (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)") {
    if ($proc.HasExited -or $drain.ElapsedMilliseconds -ge 10000) {
        throw 'Refuse restart with active children'
    }
    Start-Sleep -Milliseconds 500
}
# Reconstruct persistent Ollama settings, with user values taking precedence.
foreach ($item in @(Get-ChildItem Env:OLLAMA_*)) {
    [Environment]::SetEnvironmentVariable($item.Name, $null, 'Process')
}
foreach ($scope in @('Machine', 'User')) {
    foreach ($entry in [Environment]::GetEnvironmentVariables($scope).GetEnumerator()) {
        if ($entry.Key -like 'OLLAMA_*') {
            [Environment]::SetEnvironmentVariable($entry.Key, $entry.Value, 'Process')
        }
    }
}
$env:OLLAMA_HOST = '127.0.0.1:11434'
$log = Join-Path $env:LOCALAPPDATA ('Ollama\serve-health-' + [guid]::NewGuid() + '.log')
[void][IO.Directory]::CreateDirectory((Split-Path -Parent $log))
$owners = @(Listener)
if ($proc.HasExited -or $owners.Count -ne 1 -or $owners[0] -ne $proc.Id) {
    throw 'Listener changed'
}
if (Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)") {
    throw 'Refuse restart with active children'
}
$null = New-Item -ItemType File -Path $log
$proc.Kill()
if (!$proc.WaitForExit(5000)) { throw 'Old listener did not exit' }
$new = Start-Process -FilePath $exe -ArgumentList 'serve' -WindowStyle Hidden -RedirectStandardError $log -PassThru
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    if ($new.HasExited) { throw 'New server exited' }
    if ((Listener) -contains $new.Id) { exit 0 }
}
throw 'New listener not ready'
