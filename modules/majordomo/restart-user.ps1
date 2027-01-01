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
$command = '^\s*"?(?:' + [regex]::Escape($exe) + '|ollama(?:\.exe)?)"?\s+serve\s*$'
if ($owner.ReturnValue -ne 0 -or $owner.Sid -ne $me.User.Value -or
    $proc.Path -ne $exe -or $info.CommandLine -notmatch $command -or
    $proc.SessionId -ne (Get-Process -Id $PID).SessionId -or $proc.HasExited) {
    throw 'Refuse unverified Ollama process'
}
$proc.Kill()
if (!$proc.WaitForExit(5000)) { throw 'Old listener did not exit' }
$new = Start-Process -FilePath $exe -ArgumentList 'serve' -WindowStyle Hidden -PassThru
for ($i = 0; $i -lt 20; $i++) {
    Start-Sleep -Milliseconds 500
    if ($new.HasExited) { throw 'New server exited' }
    if ((Listener) -contains $new.Id) { exit 0 }
}
throw 'New listener not ready'
