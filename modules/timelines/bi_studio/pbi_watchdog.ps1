# Stops Power BI Desktop started by pbi_engine.py when free RAM falls below 1.5 GB, so the box stays healthy.
$log = Join-Path $env:USERPROFILE 'DERPYBase\.sandbox\bi-round\pbi-watchdog.log'
while ($true) {
  $py = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? { $_.CommandLine -like '*pbi_engine.py*' }
  if (-not $py) { Start-Sleep 60; if (-not (Get-CimInstance Win32_Process -Filter "Name='python.exe'" | ? { $_.CommandLine -like '*pbi_engine.py*' })) { break } ; continue }
  $free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB
  if ($free -lt 1.5) {
    foreach ($p in $py) {
      $desk = Get-CimInstance Win32_Process -Filter "ParentProcessId=$($p.ProcessId) AND Name='PBIDesktop.exe'"
      foreach ($d in $desk) {
        Get-CimInstance Win32_Process -Filter "ParentProcessId=$($d.ProcessId) AND Name='msmdsrv.exe'" | % { Stop-Process -Id $_.ProcessId -Force -ea 0 }
        Stop-Process -Id $d.ProcessId -Force -ea 0
        Add-Content $log ("{0:o} free {1:N1} GB: stopped PBIDesktop {2} started by pbi_engine {3}" -f (Get-Date).ToUniversalTime(), $free, $d.ProcessId, $p.ProcessId)
      }
    }
  }
  Start-Sleep 2
}