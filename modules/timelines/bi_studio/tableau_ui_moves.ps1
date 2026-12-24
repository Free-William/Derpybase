# SPDX-License-Identifier: Apache-2.0
# tableau-desktop-log moves I1-I8 on Tableau Desktop (tableau_ui.py's workbook), with no real mouse or
# keyboard and no screen takeover:
#   - clicks and hovers are mouse messages posted to Tableau's own window (the real cursor never moves);
#   - menus, dialogs and the file dialog are driven through UI Automation and window messages;
#   - marks are found in a PrintWindow capture of Tableau's own window (no screen needed);
#   - each move is timed from the post until Tableau's log goes quiet after its last
#     "Finished rendering sheet" (log time, same clock);
#   - answers are read back from Tableau (Windows' built-in OCR on the capture for the KPI and Held
#     tiles, Data Guide text, the log's result sizes) and compared with the DuckDB-agreed answers.
# Setup, untimed except where noted: open the workbook from the command line, then give `facts` a
# Tableau-managed extract through Data > facts > Extract Data (its own dialogs; its time is recorded),
# so the source file is free for the late file to land on (I8).
# Log lines are read for timing only and never copied out (Tableau's log carries account details).
# Usage: powershell -File tableau_ui_moves.ps1 -Book BOOK.twb -Source FACTS.hyper -After AFTER.hyper -SourceBefore COPY_OF_FACTS.hyper
#          -Answers CAPTURE_DIR -Prefix gearwell-bonkers-20-tableau-hyper-engine -Out OUT.json [-Reps 5] [-Moves I2,I3,...]
param([string]$Book, [string]$Source, [string]$After, [string]$SourceBefore, [string]$Answers, [string]$Prefix, [string]$Out,
      [int]$Reps = 5, [string]$Moves = 'I2,I3,I4,I5,I6,I7,I8', [string]$Ocr = "$PSScriptRoot\ocr_window.ps1",
      [string]$LateFile = '')   # I8a: a .hyper holding only the late rows in a facts table
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class TabUi {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int cx, int cy, uint f);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, string l);
}
'@
$A = [System.Windows.Automation.AutomationElement]; $TS = [System.Windows.Automation.TreeScope]
function New-Cond($prop, $val) { New-Object System.Windows.Automation.PropertyCondition($prop, $val) }
$log = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Tableau Repository\Logs\log.txt'
function Get-Answer($m) { (Get-Content (Join-Path $Answers "$Prefix-$m.json") -Raw | ConvertFrom-Json).runs[0].answer }

# ---- menus and dialogs ----

function Open-Menu($path) {
  $item = $null; $root = $main     # each name is looked up inside the menu item before it
  foreach ($name in $path) {
    for ($try = 0; $try -lt 40; $try++) {
      $item = $root.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::MenuItem))) |
        Where-Object { $_.Current.Name -eq $name } | Select-Object -First 1
      if ($item) { break }; Start-Sleep -Milliseconds 500
    }
    if (-not $item) { throw "menu item $name not found" }
    $p = $null; $root = $item
    if ($name -ne $path[-1] -and $item.TryGetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern, [ref]$p)) { $p.Expand(); Start-Sleep -Milliseconds 700 }
  }
  $item
}
function Get-Dialog($name, $secs = 60) {
  for ($i = 0; $i -lt $secs * 2; $i++) {
    $d = $main.FindFirst($TS::Children, (New-Cond $A::NameProperty $name)); if ($d) { return $d }; Start-Sleep -Milliseconds 500 }
  throw "dialog $name did not appear"
}
function Click-Element($el) {
  $r = $el.Current.BoundingRectangle; $h = [IntPtr]$el.Current.NativeWindowHandle
  $walk = [System.Windows.Automation.TreeWalker]::ControlViewWalker; $e = $el
  while ($h -eq [IntPtr]::Zero -and $e) { $e = $walk.GetParent($e); if ($e) { $h = [IntPtr]$e.Current.NativeWindowHandle } }
  $pt = New-Object TabUi+POINT; $pt.X = [int]($r.X + $r.Width / 2); $pt.Y = [int]($r.Y + $r.Height / 2)
  [void][TabUi]::ScreenToClient($h, [ref]$pt); $lp = [IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xffff))
  [void][TabUi]::PostMessage($h, 0x0200, [IntPtr]0, $lp); [void][TabUi]::PostMessage($h, 0x0201, [IntPtr]1, $lp); [void][TabUi]::PostMessage($h, 0x0202, [IntPtr]0, $lp)
}

# ---- open (setup, untimed apart from open_s) ----
function Open-Book {
  $before = @(Get-Process tableau -ErrorAction SilentlyContinue | ForEach-Object Id)
  Start-Process 'C:\Program Files\Tableau\Tableau 2026.3\bin\tableau.exe' -ArgumentList ('"' + $Book + '"')
  $t = Get-Date; $p = $null
  for ($i = 0; $i -lt 900 -and -not $p; $i++) {
    Start-Sleep 1
    $p = Get-Process tableau -ErrorAction SilentlyContinue | Where-Object { $before -notcontains $_.Id -and $_.MainWindowTitle -like 'Tableau - *' } | Select-Object -First 1
  }
  if (-not $p) { throw 'Tableau did not open the workbook' }
  $script:tpid = $p.Id
  Set-Content -Path "$env:TEMP\tab-ui-pid.txt" -Value $p.Id
  for ($i = 0; $i -lt 3600; $i++) {     # wait for the dashboard's first full drawing
    Start-Sleep 1
    if (@(Get-Content $log | Where-Object { $_ -match "`"pid`":$($p.Id)," -and $_ -match 'Finished rendering sheet: BI' }).Count) { break }
  }
  $script:openS = [Math]::Round(((Get-Date) - $t).TotalSeconds, 1)
  Start-Sleep 8
  $p.Refresh(); $script:hwnd = $p.MainWindowHandle; $script:main = $A::FromHandle($script:hwnd)   # not the splash screen's
  [void][TabUi]::SetWindowPos($script:hwnd, [IntPtr]::Zero, -8, -8, 2576, 1408, 0x14)            # same size each run, not activated
  Start-Sleep 2
  # Tableau offers back autosaved copies of workbooks from earlier sessions: close that panel with its
  # close button (the copies are kept; nothing is deleted) so the menus are free
  for ($i = 0; $i -lt 10; $i++) {
    $rec = $script:main.FindFirst($TS::Children, (New-Cond $A::NameProperty 'File Recovery')); if (-not $rec) { break }
    Click-Element ($rec.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::Button))) | Where-Object { $_.Current.Name -eq '' } | Select-Object -First 1)
    Start-Sleep 2
  }
}
function Close-Book { Stop-Process -Id $script:tpid -Force -ErrorAction SilentlyContinue; Start-Sleep 5 }
function Get-LogLines($from) { @(Get-Content $log | Select-Object -Skip $from) }
function Get-LogCount { @(Get-Content $log).Count }
# wait until Tableau's log has no render or query line for $quiet ms; return ms from $t0 to the last
# "Finished rendering sheet", the result sizes seen, and whether anything rendered
function Wait-Quiet($from, [datetime]$t0, [int]$quiet = 1500, [int]$limit = 600000) {
  $last = $null; $sizes = @(); $seen = 0; $sw = [Diagnostics.Stopwatch]::StartNew(); $lastChange = 0
  while ($sw.ElapsedMilliseconds -lt $limit) {
    Start-Sleep -Milliseconds 150
    $lines = Get-LogLines $from
    $mine = @($lines | Where-Object { $_ -match "`"pid`":$tpid," -and $_ -match 'Finished rendering sheet|qp-query-result-size|end-visual-controller|qp-batch-summary|end-dashboard-widget' })
    if ($mine.Count -ne $seen) { $seen = $mine.Count; $lastChange = $sw.ElapsedMilliseconds }
    if ($seen -gt 0 -and $sw.ElapsedMilliseconds - $lastChange -ge $quiet) { break }
  }
  foreach ($l in $mine) {
    if ($l -match '"ts":"([^"]+)"') { $ts = [datetime]::ParseExact($Matches[1], 'yyyy-MM-ddTHH:mm:ss.fff', $null) }
    if ($l -match 'Finished rendering sheet' -and $ts -ge $t0.AddMilliseconds(-1)) { $last = $ts }
    if ($l -match '"num-rows":(\d+)') { $sizes += [int]$Matches[1] }
  }
  [ordered]@{ ms = $(if ($last) { [Math]::Round(($last - $t0).TotalMilliseconds, 1) } else { $null }); sizes = $sizes
              timed_out = ($sw.ElapsedMilliseconds -ge $limit) }
}

function Get-Capture {
  $rc = New-Object TabUi+RECT; [void][TabUi]::GetWindowRect($hwnd, [ref]$rc)
  $bmp = New-Object Drawing.Bitmap ($rc.R - $rc.L), ($rc.B - $rc.T)
  $g = [Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc(); [void][TabUi]::PrintWindow($hwnd, $dc, 2); $g.ReleaseHdc($dc); $g.Dispose()
  $script:origin = @($rc.L, $rc.T)
  $bmp
}
function Read-Number($x, $y, $w, $h) {
  $png = Join-Path $env:TEMP "tab-ui-cap-$tpid.png"
  $b = Get-Capture; $b.Save($png); $b.Dispose()
  # no one scale and black-and-white cut reads every tile, so try a few and keep the first reading that
  # is a whole number grouped in threes (a misread group fails that and the next setting is tried)
  :tries foreach ($scale in 3, 4, 2) { foreach ($cut in 220, 170, 200) {
    $text = (& powershell -NoProfile -ExecutionPolicy Bypass -File $Ocr -Png $png -X $x -Y $y -W $w -H $h -Scale $scale -Cut $cut) -join ' '
    if ((($text -replace '[Ss]', '5' -replace '[Oo]', '0' -replace '[Il|]', '1' -replace 'B', '8') -replace '\s', '') -match '^\d{1,3}([.,]\d{3})*$') { break tries }
    $text = ''
  } }
  if ($env:TAB_UI_KEEP) { Copy-Item $png $env:TAB_UI_KEEP -Force }; Remove-Item $png
  # OCR reads "," as "." and some digits as letters; keep a decimal point only when one is 6 places from the end
  $t = ($text -replace '[Ss]', '5' -replace '[Oo]', '0' -replace '[Il|]', '1' -replace 'B', '8') -replace '[^0-9.,]', ''
  $digits = $t -replace '[.,]', ''
  if (-not $digits) { return $null }
  if ($t -match '[.,](\d{6})$') { return [double]($digits.Substring(0, $digits.Length - 6) + '.' + $digits.Substring($digits.Length - 6)) }
  [double]$digits
}
function Send-Mouse($cx, $cy, [switch]$Hover) {
  $pt = New-Object TabUi+POINT; $pt.X = $script:origin[0] + $cx; $pt.Y = $script:origin[1] + $cy
  [void][TabUi]::ScreenToClient($hwnd, [ref]$pt)
  $lp = [IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xffff))
  [void][TabUi]::PostMessage($hwnd, 0x0200, [IntPtr]0, $lp)
  if (-not $Hover) { [void][TabUi]::PostMessage($hwnd, 0x0201, [IntPtr]1, $lp); [void][TabUi]::PostMessage($hwnd, 0x0202, [IntPtr]0, $lp) }
}
function Test-Blue($c) { $c.B -gt 140 -and $c.R -lt 110 }
# bars of a horizontal bar sheet: the column just right of its axis, one run of bar colour per bar
function Find-Bars($bmp, $xa, $xb, $ya, $yb) {
  $x0 = $null
  for ($x = $xa; $x -lt $xb -and -not $x0; $x++) { $n = 0; for ($y = $ya; $y -lt $yb; $y += 2) { if (Test-Blue $bmp.GetPixel($x, $y)) { $n++ } }; if ($n -gt ($yb - $ya) / 4) { $x0 = $x + 2 } }
  # bars sit a few pixels apart and can touch, so take the first and last bar edges and space the n
  # bars evenly between them (n from the I1 answer)
  $first = $null; $last = $null
  for ($y = $ya; $y -lt $yb; $y++) { if (Test-Blue $bmp.GetPixel($x0, $y)) { if ($null -eq $first) { $first = $y }; $last = $y } }
  $step = ($last + 1 - $first) / $script:nbars
  @{ x = $x0 + 20; ys = @(0..($script:nbars - 1) | ForEach-Object { [int]($first + ($_ + 0.5) * $step) }); step = $step }
}

# ---- give facts a Tableau-managed extract, once per workbook (setup; its time is recorded) ----
# Data > facts > Extract Data > Save Settings, name the file, File > Save; then reopen, so Tableau no
# longer holds the source file and the late file can land on it (I8). A copy of the fresh extract
# lets each I8 run start from the same state.
$extract = [IO.Path]::ChangeExtension($Source, '.tableau-extract.hyper')
$pristine = "$extract.pristine"
$extractMs = $null
Open-Book
if (-not (Select-String -Path $Book -Pattern '<extract ' -Quiet)) {
  if (Test-Path $extract) { Remove-Item $extract }
  (Open-Menu @('Data', 'facts', 'Extract Data...')).GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
  $dlg = Get-Dialog 'Extract Data'
  Click-Element ($dlg.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::Button))) | Where-Object { $_.Current.Name -eq 'Save Settings' } | Select-Object -First 1)
  $save = Get-Dialog 'Save Extract As'
  $edit = $save.FindAll($TS::Descendants, (New-Cond $A::AutomationIdProperty '1001')) | Where-Object { $_.Current.ClassName -eq 'Edit' } | Select-Object -First 1
  $ok = $save.FindAll($TS::Descendants, (New-Cond $A::AutomationIdProperty '1')) | Where-Object { $_.Current.ClassName -eq 'Button' } | Select-Object -First 1
  [void][TabUi]::SendMessage([IntPtr]$edit.Current.NativeWindowHandle, 0x000C, [IntPtr]::Zero, $extract)
  $n0 = Get-LogCount; $t0 = Get-Date
  [void][TabUi]::PostMessage([IntPtr]$ok.Current.NativeWindowHandle, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero)
  $ex = Wait-Quiet $n0 $t0 3000 7200000
  $extractMs = $ex.ms
  Start-Sleep 3
  (Open-Menu @('File', 'Save')).GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
  Start-Sleep 5
  Close-Book
  Copy-Item $extract $pristine -Force
  Open-Book
}
$free = $true; try { $fs = [IO.File]::Open($Source, 'Open', 'ReadWrite', 'None'); $fs.Close() } catch { $free = $false }
# ---- layout (capture coordinates; the dashboard is a fixed 1800 x 1000) ----
$ans1 = (Get-Content (Join-Path $Answers "$Prefix-I1.json") -Raw | ConvertFrom-Json).runs[0].answer
$script:nbars = @($ans1.area).Count
$bmp = Get-Capture
$area = Find-Bars $bmp 270 360 265 605
$top = Find-Bars $bmp 1480 1560 265 605
# Trend: the line's first and last columns are months 0 and 59
$tx = @(); for ($x = 860; $x -lt 1426; $x++) { for ($y = 280; $y -lt 630; $y++) { if (Test-Blue $bmp.GetPixel($x, $y)) { $tx += $x; break } } }
$bmp.Dispose()
$ans1 = (Get-Content (Join-Path $Answers "$Prefix-I1.json") -Raw | ConvertFrom-Json).runs[0].answer
$areas = @($ans1.area | ForEach-Object { [int]$_[0] })
if ($area.ys.Count -ne $areas.Count -or $top.ys.Count -ne $areas.Count) { throw "bars found: Area $($area.ys.Count), Top $($top.ys.Count), want $($areas.Count)" }
$pick = $ans1.area | Where-Object { $_[0] -ge 0 } | Sort-Object @{e = { -[int64]$_[1] } }, @{e = { $_[0] } } | Select-Object -First 1
$ix = [Array]::IndexOf($areas, [int]$pick[0])
$i4 = Get-Answer 'I4'; $p = [int]$i4.period
$months = @($ans1.trend | ForEach-Object { [int]$_[0] })
$mx = [int]($tx[0] + ($tx[-1] - $tx[0]) * [Array]::IndexOf($months, $p) / ($months.Count - 1))
$bmp = Get-Capture; $my = $null; for ($y = 280; $y -lt 630 -and -not $my; $y++) { if (Test-Blue $bmp.GetPixel($mx, $y)) { $my = $y + 1 } }; $bmp.Dispose()
$KPI = @(600, 160, 340, 28); $HELD = @(1900, 160, 115, 28)
$MEAS_NEXT = @(1285, 143); $MEAS_PREV = @(1267, 143); $DAY_PREV = @(1628, 143); $DAY_NEXT = @(1646, 143)
$total = Read-Number @KPI

function Invoke-Move($action, [int]$limit = 600000) { $n0 = Get-LogCount; $t0 = Get-Date; & $action; Wait-Quiet $n0 $t0 1500 $limit }
function Get-Median($vals) {
  $s = @($vals | Sort-Object)
  if ($s.Count -eq 0) { return $null }
  $mid = [int][Math]::Floor($s.Count / 2)
  if ($s.Count % 2 -eq 1) { return [double]$s[$mid] }
  return [Math]::Round(([double]$s[$mid - 1] + [double]$s[$mid]) / 2.0, 2)
}
function Get-MarkText {
  @($main.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::Text))) | ForEach-Object { $_.Current.Name })
}
$results = [ordered]@{}
$want = [int64]$pick[1]
foreach ($m in $Moves.Split(',')) {
  $runs = @()
  for ($r = 0; $r -lt $Reps; $r++) {
    switch ($m) {
      'I2' { $w = Invoke-Move { Send-Mouse $top.x $top.ys[$ix] }; Start-Sleep 1; $v = Read-Number @KPI
             $c = Invoke-Move { Send-Mouse $top.x $top.ys[$ix] }; Start-Sleep 1
             $runs += [ordered]@{ ms = $w.ms; kpi = $v; agree = ($w.ms -ne $null -and $v -eq $want); clear_ms = $c.ms; back = (Read-Number @KPI) } }
      'I3' { $w = Invoke-Move { Send-Mouse $area.x $area.ys[$ix] }; Start-Sleep 1; $t = Get-MarkText; $v = Read-Number @KPI
             $c = Invoke-Move { Send-Mouse $area.x $area.ys[$ix] }; Start-Sleep 1
             $kpiKept = ($v -eq $total)
             $runs += [ordered]@{ ms = $w.ms; mark_shows = ($t -contains ('{0:N0}' -f $want)); kpi_total_kept = $kpiKept
                                  kpi_read = $v; agree = ($w.ms -ne $null -and $t -contains ('{0:N0}' -f $want) -and $kpiKept); clear_ms = $c.ms } }
      'I4' { $w = Invoke-Move { Send-Mouse $mx $my }; Start-Sleep 1
             $c = Invoke-Move { Send-Mouse $mx $my }; Start-Sleep 1; $backKpi = Read-Number @KPI
             # the member-month rows have no service day, so Days also draws one empty-day bucket: n + 1 rows
             $runs += [ordered]@{ ms = $w.ms; sizes = ($w.sizes -join '|'); agree = ($w.ms -ne $null -and $c.ms -ne $null -and $backKpi -eq $total -and ($w.sizes -contains $i4.days.Count -or $w.sizes -contains ($i4.days.Count + 1))); back_ms = $c.ms; clear_ms = $c.ms } }
      'I5' { $w = Invoke-Move { Send-Mouse @MEAS_NEXT }; Start-Sleep 1; $v = Read-Number @KPI
             $c = Invoke-Move { Send-Mouse @MEAS_PREV }; Start-Sleep 1
             $k = [double](Get-Answer 'I5').kpi[0]
             $runs += [ordered]@{ ms = $w.ms; kpi = $v; agree = ($w.ms -ne $null -and $v -ne $null -and [Math]::Abs($v - $k) -le 1e-6); clear_ms = $c.ms } }
      'I6' { # a posted hover does not raise Tableau's tooltip (it checks the real cursor), so the mark is
             # clicked, which shows the same tooltip with the Trend sheet inside it for that area
             $w = Invoke-Move { Send-Mouse $area.x $area.ys[$ix] }; Start-Sleep 1
             $tips = @($A::RootElement.FindAll($TS::Children, (New-Cond $A::ProcessIdProperty $tpid)) | ForEach-Object {
                     $_.FindAll($TS::Descendants, [System.Windows.Automation.Condition]::TrueCondition) | ForEach-Object { $_.Current.Name } })
             [void](Invoke-Move { Send-Mouse $area.x $area.ys[$ix] }); Start-Sleep 1
             $runs += [ordered]@{ ms = $w.ms; sizes = ($w.sizes -join '|'); tooltip_value = ($tips -match ('{0:N0}' -f $want)).Count -gt 0
                                  how = 'click'; agree = ($w.ms -ne $null -and ($tips -match ('{0:N0}' -f $want)).Count -gt 0) } }   # the trend inside the tooltip is drawn as a picture; its query can come from Tableau's cache
      'I7' { $frames = (Get-Answer 'I7'); $steps = @(); $ok = $true
             # the slider opens on the last day; step back through indices 3..0 (timed), advance untimed to 3,
             # then time stepping forward onto the last day ($frames.Count - 1) so all 5 days are measured.
             for ($d = $frames.Count - 2; $d -ge 0; $d--) {
               $w = Invoke-Move { Send-Mouse @DAY_PREV }; Start-Sleep 1; $h = Read-Number @HELD
               $steps += [ordered]@{ day = $frames[$d].day; ms = $w.ms; held = $h; sizes = ($w.sizes -join '|') }
               if ($w.ms -eq $null -or $h -ne $frames[$d].held -or $w.sizes -notcontains $frames[$d].counts.Count) { $ok = $false } }
             for ($d = 1; $d -lt ($frames.Count - 1); $d++) { [void](Invoke-Move { Send-Mouse @DAY_NEXT }) }
             $lastIdx = $frames.Count - 1
             $wLast = Invoke-Move { Send-Mouse @DAY_NEXT }; Start-Sleep 1; $hLast = Read-Number @HELD
             $steps += [ordered]@{ day = $frames[$lastIdx].day; ms = $wLast.ms; held = $hLast; sizes = ($wLast.sizes -join '|') }
             if ($wLast.ms -eq $null -or $hLast -ne $frames[$lastIdx].held -or $wLast.sizes -notcontains $frames[$lastIdx].counts.Count) { $ok = $false }
             $allTimed = (@($steps | Where-Object { $_.ms -eq $null }).Count -eq 0)
             $ms = @($steps | ForEach-Object { $_.ms })
             $runs += [ordered]@{ ms = $(if ($allTimed) { Get-Median $ms } else { $null }); steps = $steps; agree = ($ok -and $allTimed) } }
      'I8' { $a8 = Get-Answer 'I8'
             # each run starts from the same state: Tableau closed, its fresh extract and the source put
             # back, the workbook reopened (all untimed); then the late file lands on the source and
             # Data > facts > Extract > Refresh > Yes is timed until the dashboard has drawn again
             if ($r -gt 0 -or -not $free) {
               Close-Book; Copy-Item $pristine $extract -Force; [IO.File]::Copy($SourceBefore, $Source, $true); Open-Book }
             [IO.File]::Copy($After, $Source, $true)
             (Open-Menu @('Data', 'facts', 'Extract', 'Refresh')).GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
             $yes = $null
             for ($i = 0; $i -lt 60 -and -not $yes; $i++) {
               $dlg = $main.FindFirst($TS::Children, (New-Cond $A::ClassNameProperty 'OptionalDialog'))
               if ($dlg) { $yes = $dlg.FindFirst($TS::Descendants, (New-Cond $A::NameProperty 'Yes')) }; if (-not $yes) { Start-Sleep -Milliseconds 250 } }
             $rc = $yes.Current.BoundingRectangle; $dh = [IntPtr]$dlg.Current.NativeWindowHandle
             $pt = New-Object TabUi+POINT; $pt.X = [int]($rc.X + $rc.Width / 2); $pt.Y = [int]($rc.Y + $rc.Height / 2)
             [void][TabUi]::ScreenToClient($dh, [ref]$pt); $lp = [IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xffff))
             $w = Invoke-Move { [void][TabUi]::PostMessage($dh, 0x0200, [IntPtr]0, $lp); [void][TabUi]::PostMessage($dh, 0x0201, [IntPtr]1, $lp); [void][TabUi]::PostMessage($dh, 0x0202, [IntPtr]0, $lp) } 7200000
             Start-Sleep 1; $v = Read-Number @KPI
             $runs += [ordered]@{ ms = $w.ms; kpi = $v; agree = ($w.ms -ne $null -and $v -eq [int64]$a8.tiles.kpi[0]); timed_out = $w.timed_out } }
      'I8a' { # like for like with an incremental append: Data > facts > Extract > Append Data from File, the
              # late rows alone ($LateFile), from the same fresh extract each run; timed from the file
              # dialog's Open until the dashboard has drawn again
              $a8 = Get-Answer 'I8'
              if ($r -gt 0 -or -not $free) { Close-Book; Copy-Item $pristine $extract -Force; [IO.File]::Copy($SourceBefore, $Source, $true); Open-Book }
              $app = Open-Menu @('Data', 'facts', 'Extract', 'Append Data from File...')
              $app.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
              $open = $null
              for ($i = 0; $i -lt 120 -and -not $open; $i++) {
                $open = $A::RootElement.FindAll($TS::Children, (New-Cond $A::ProcessIdProperty $tpid)) | ForEach-Object {
                  $_.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty '#32770')) } | Select-Object -First 1
                if (-not $open) { $open = $main.FindFirst($TS::Children, (New-Cond $A::ClassNameProperty '#32770')) }
                if (-not $open) { Start-Sleep -Milliseconds 250 } }
              if (-not $open) { throw 'file dialog not found' }
              $edit = $open.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'Edit')) | Select-Object -First 1
              $ok = $open.FindAll($TS::Descendants, (New-Cond $A::AutomationIdProperty '1')) | Where-Object { $_.Current.ClassName -eq 'Button' } | Select-Object -First 1
              [void][TabUi]::SendMessage([IntPtr]$edit.Current.NativeWindowHandle, 0x000C, [IntPtr]::Zero, $LateFile)
              # Tableau reports the append in a message box (rows added) and redraws once it is closed: time
              # from Open to the box, close it at once (a posted click on its OK), then to the last redraw
              $n0 = Get-LogCount; $t0 = Get-Date
              [void][TabUi]::PostMessage([IntPtr]$ok.Current.NativeWindowHandle, 0x00F5, [IntPtr]::Zero, [IntPtr]::Zero)
              $box = $null; $sw = [Diagnostics.Stopwatch]::StartNew()
              while (-not $box -and $sw.ElapsedMilliseconds -lt 900000) {
                $box = $main.FindFirst($TS::Children, (New-Cond $A::ClassNameProperty 'QMessageBox'))
                if (-not $box -and $sw.ElapsedMilliseconds % 2000 -lt 25) {   # a box may also come up on its own
                  $box = $A::RootElement.FindAll($TS::Children, (New-Cond $A::ProcessIdProperty $tpid)) | Where-Object { $_.Current.ClassName -eq 'QMessageBox' } | Select-Object -First 1 }
                if (-not $box) { Start-Sleep -Milliseconds 20 } }
              $boxMs = $sw.Elapsed.TotalMilliseconds
              if (-not $box) {   # no rows-added box in 15 min: say what is on screen instead, and mark the run not done
                $wins = @($A::RootElement.FindAll($TS::Children, (New-Cond $A::ProcessIdProperty $tpid)) | ForEach-Object { $_ } ; $main.FindAll($TS::Children, $([System.Windows.Automation.Condition]::TrueCondition)) | ForEach-Object { $_ }) |
                        ForEach-Object { '{0}:{1}' -f $_.Current.ClassName, ($_.Current.Name -replace '[\w.+-]+@[\w.-]+', '<email>' -replace '[A-Za-z]:\\[^ ]*', '<path>') }
                $runs += [ordered]@{ ms = $null; to_box_ms = $null; box = $null; agree = $false; timed_out = $true; how = 'append late rows'
                                     windows = @($wins | Select-Object -Unique -First 20) }
                break }   # leaves the switch only: the next run starts fresh
              $boxText = @($box.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::Text))) | ForEach-Object { $_.Current.Name }) -join ' '
              $okBtn = $box.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::Button))) | Select-Object -First 1
              $tDismiss = Get-Date; Click-Element $okBtn
              $w = Wait-Quiet $n0 $tDismiss 1500 600000
              $ms = $(if ($w.ms -ne $null) { [Math]::Round($boxMs + [Math]::Max(0, $w.ms), 1) } else { $null })
              Start-Sleep 1; $v = Read-Number @KPI
              $runs += [ordered]@{ ms = $ms; to_box_ms = [Math]::Round($boxMs, 1); redraw_ms = $w.ms; box = $boxText; kpi = $v
                                   agree = ($ms -ne $null -and $v -eq [int64]$a8.tiles.kpi[0]); timed_out = $w.timed_out; how = 'append late rows' } }
    }
    Write-Host "$m run $r $($runs[-1] | ConvertTo-Json -Compress -Depth 4)"
  }
  $ok = @($runs | Where-Object { $_.ms -ne $null } | ForEach-Object { $_.ms } | Sort-Object)
  $allComplete = ($runs.Count -eq $Reps -and $ok.Count -eq $Reps)
  $results[$m] = [ordered]@{ median_ms = $(if ($allComplete) { Get-Median $ok }); best_ms = $(if ($allComplete) { $ok[0] })
                             agree = ($allComplete -and @($runs | Where-Object { -not $_.agree }).Count -eq 0); runs = $runs }
}
$doc = [ordered]@{ pid = $tpid; open_s = $openS; extract_ms = $extractMs; source_free_after_extract = $free; total = $total
                   layout = [ordered]@{ area_x = $area.x; top_x = $top.x; trend_first = $tx[0]; trend_last = $tx[-1]; i4_point = @($mx, $my) }
                   moves = $results }
$doc | ConvertTo-Json -Depth 8 | Set-Content -Encoding ascii $Out
