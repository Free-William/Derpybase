# SPDX-License-Identifier: Apache-2.0
# pbi-desktop-uia moves I2-I8 on Power BI Desktop's move-set report (pbi_model.write(visuals='ui')),
# with no real mouse or keyboard and no screen takeover. Run against a Power BI Desktop already
# showing the report with its data loaded.
#   Every move is a mouse message posted to the report pane's own window (the real cursor does not
#   move, nothing else gets input), at the centre of the element Windows UI Automation reports for it:
#   a slicer item, a bar, a line point, the ribbon's Refresh button.
#   Each move is timed from the post until the report shows the answer, read through UI Automation
#   (Power BI exposes every card, slicer item, bar and table cell to it, as it does for screen
#   readers); one poll is a few ms, so that is the resolution. The value shown is compared with the
#   DuckDB-agreed answer; a move whose answer never shows is recorded as not agreeing, with the time
#   it was given (30 s, or 2 h for the refresh).
#   I2 a Top bar (areas largest first): click the largest area; the card (filtered) shows its amount.
#   I3 an Area bar: click the largest area's bar; the card (cross-filtered) shows that area's amount.
#   I4 a Trend point: click the I4 month; Days keeps only that month's days (the others go blank).
#   I5 the measure slicer: pick swap; the card shows the swap value.
#   I6 Area's tooltip: hover (posted mouse moves) the largest area's bar; the tooltip shows its value.
#   I7 the as-of day slicer: step back through the days; Held and AsOf recount for each.
#   I8 the late file lands on the late table's source file; Home > Refresh; the card shows the new total.
# Usage: powershell -File pbi_ui_moves.ps1 -ProcId PID -Answers CAPTURE_DIR -Prefix PREFIX
#          -Late LATE.parquet -Current WORK\late_current.parquet -Empty WORK\late_empty.parquet -Out OUT.json [-Reps 5]
param([int]$ProcId, [string]$Answers, [string]$Prefix, [string]$Late, [string]$Current, [string]$Empty,
      [string]$Out, [int]$Reps = 5, [string]$Moves = 'I2,I3,I4,I5,I6,I7,I8')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices; using System.Text;
public static class PbiUi {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr p, EnumProc f, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref POINT p);
}
'@
$A = [System.Windows.Automation.AutomationElement]; $TS = [System.Windows.Automation.TreeScope]
function New-Cond($prop, $val) { New-Object System.Windows.Automation.PropertyCondition($prop, $val) }
function Get-Answer($m) { (Get-Content (Join-Path $Answers "$Prefix-$m.json") -Raw | ConvertFrom-Json).runs[0].answer }
$w = $A::RootElement.FindFirst($TS::Children, (New-Cond $A::ProcessIdProperty $ProcId))
$widgets = New-Object System.Collections.ArrayList
[void][PbiUi]::EnumChildWindows([IntPtr]$w.Current.NativeWindowHandle, {
    param($h, $l)
    $sb = New-Object Text.StringBuilder 256; [void][PbiUi]::GetClassName($h, $sb, 256)
    if ($sb.ToString() -eq 'Chrome_RenderWidgetHostHWND' -and [PbiUi]::IsWindowVisible($h)) { [void]$widgets.Add($h) }
    $true }, [IntPtr]::Zero)
$pane = $widgets[0]

function Send-Mouse($el, [switch]$Hover, [int]$dx = 0) {
  $r = $el.Current.BoundingRectangle
  $pt = New-Object PbiUi+POINT; $pt.X = [int]($r.X + $r.Width / 2) + $dx; $pt.Y = [int]($r.Y + $r.Height / 2)
  [void][PbiUi]::ScreenToClient($pane, [ref]$pt); $lp = [IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xffff))
  [void][PbiUi]::PostMessage($pane, 0x0200, [IntPtr]0, $lp)
  if (-not $Hover) { [void][PbiUi]::PostMessage($pane, 0x0201, [IntPtr]1, $lp); [void][PbiUi]::PostMessage($pane, 0x0202, [IntPtr]0, $lp) }
}
# a visual's container, found by the header text Power BI gives it ("value by area", "metric", ...)
function Get-Box($header) {
  $walk = [System.Windows.Automation.TreeWalker]::ControlViewWalker
  $t = $w.FindAll($TS::Descendants, (New-Cond $A::NameProperty $header)) | Select-Object -First 1
  $e = $t; for ($i = 0; $i -lt 8 -and $e; $i++) { $e = $walk.GetParent($e); if ($e.Current.ClassName -match 'visualContainer( |$)') { return $e } }
  $walk.GetParent($walk.GetParent($t))
}
function Get-Items($box, $type) { @($box.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty $type))) }
$LI = [System.Windows.Automation.ControlType]::ListItem; $CB = [System.Windows.Automation.ControlType]::CheckBox
function Get-Card($box) { $c = $box.FindFirst($TS::Descendants, (New-Cond $A::ClassNameProperty 'card')); if ($c) { $c.Current.Name } }
function Get-Number($text) { if ($text -match '([\d,]+(\.\d+)?)\.?$') { [double]($Matches[1] -replace ',', '') } }
# post, then poll $test (a scriptblock returning $true when the answer shows) until it holds
function Invoke-Move($post, $test, [int]$limitMs = 30000) {
  $sw = [Diagnostics.Stopwatch]::StartNew(); & $post
  while ($sw.ElapsedMilliseconds -lt $limitMs) { if (& $test) { return [Math]::Round($sw.Elapsed.TotalMilliseconds, 1) }; Start-Sleep -Milliseconds 5 }
  $null
}

$ans1 = Get-Answer 'I1'
$pick = $ans1.area | Where-Object { $_[0] -ge 0 } | Sort-Object @{e = { -[int64]$_[1] } }, @{e = { $_[0] } } | Select-Object -First 1
$want = [int64]$pick[1]; $total = [int64]$ans1.kpi[0]
# Chromium builds its accessibility tree on the first UI Automation request, so wait for it
for ($i = 0; $i -lt 120 -and -not $kpiCard; $i++) {
  $kpiCard = $w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'card')) | Where-Object { $_.Current.Name -match '^value ' } | Select-Object -First 1
  if (-not $kpiCard) { Start-Sleep 1 } }
$walk = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$kpiBox = $walk.GetParent($kpiCard); $heldBox = $walk.GetParent(($w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'card')) | Where-Object { $_.Current.Name -match '^held_n ' } | Select-Object -First 1))
function Get-Kpi { Get-Number (Get-Card $kpiBox) }
function Get-Held { Get-Number (Get-Card $heldBox) }
$areaBox = Get-Box 'value by area'; $trendBox = Get-Box 'value by period'; $daysBox = Get-Box 'paid by service_day'   # Days binds [paid] (C81)
# a stacked slicer is a slicerBody of check boxes; the day slicer lies across (pbi_model), a list of tiles
function Get-SlicerBox($name) {
  $box = $w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'slicerBody')) | Where-Object { $_.Current.Name -eq $name } | Select-Object -First 1
  if (-not $box) { $box = $w.FindAll($TS::Descendants, (New-Cond $A::NameProperty $name)) | Where-Object { $_.Current.ClassName -match 'slicerItemsContainer' } | Select-Object -First 1 }
  $box }
$topBox = Get-Box 'top by area'; $metricBox = Get-SlicerBox 'metric'; $dayBox = Get-SlicerBox 'day'
$asofBox = $w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'tableEx')) | Select-Object -First 1
function Get-Bar { Get-Items $areaBox $LI | Where-Object { $_.Current.Name -eq "$want" } | Select-Object -First 1 }
function Get-Slicer($box, $name) { @(Get-Items $box $CB) + @(Get-Items $box $LI) | Where-Object { $_.Current.Name -eq $name } | Select-Object -First 1 }
# a card's element is replaced when it redraws: its runtime id tells a redraw from an unchanged value
function Get-AsofSig { (Get-Items $asofBox ([System.Windows.Automation.ControlType]::DataItem) | ForEach-Object { $_.Current.Name }) -join '|' }
function Get-Median($vals) {
  $s = @($vals | Sort-Object)
  if ($s.Count -eq 0) { return $null }
  $mid = [int][Math]::Floor($s.Count / 2)
  if ($s.Count % 2 -eq 1) { return [double]$s[$mid] }
  return [Math]::Round(([double]$s[$mid - 1] + [double]$s[$mid]) / 2.0, 2)
}
# the AsOf table draws only the rows in view (about 20 of ~175), so every row it shows, as
# "Select Row county approved chosen_n", must be a row of the DuckDB frame, and the table must show some
function Test-AsofMatches($frame) {
  $want = @{}; foreach ($row in $frame.counts) { $want[($row -join ' ')] = $true }
  $shown = @(Get-Items $asofBox ([System.Windows.Automation.ControlType]::DataItem) | ForEach-Object { $_.Current.Name } |
             Where-Object { $_ -match '^Select Row (-?\d+ \d+ \d+)$' } | ForEach-Object { $Matches[1] })
  if ($shown.Count -lt 5) { return $false }
  foreach ($r in $shown) { if (-not $want.ContainsKey($r)) { return $false } }
  $true
}function Get-TilesSig {
  # not $a: PowerShell names are case-blind and scoped dynamically, so a local $a hides $A from Get-Items
  $areaSig = @(Get-Items $areaBox $LI | ForEach-Object { $_.Current.Name }) -join ','
  $topSig = @(Get-Items $topBox $LI | ForEach-Object { $_.Current.Name }) -join ','
  "$areaSig||$topSig"
}
function Test-TilesSettled($kpiCheck, $prevSig) {
  if (-not (& $kpiCheck)) { return $false }
  $cur = Get-TilesSig
  $cur.Length -gt 2 -and ($cur -ne $prevSig -or (Get-Items $areaBox $LI).Count -gt 0)
}
function Get-CardId($box) { $c = $box.FindFirst($TS::Descendants, (New-Cond $A::ClassNameProperty 'card')); if ($c) { ($c.GetRuntimeId() -join '.') } }
# days with a value drawn (days visual binds [paid], so non-selected month days are BLANK and 0-cent days stay visible)
function Get-DayCount { @(Get-Items $daysBox $LI | Where-Object { $_.Current.Name -match '^-?\d' }).Count }
# a point of the Trend line, as an element-like object with a BoundingRectangle for Send-Mouse
function Get-TrendPoint([int]$i, [double]$v) {
  $plot = $trendBox.FindFirst($TS::Descendants, (New-Cond $A::NameProperty 'Plot area')).Current.BoundingRectangle
  $n = @($ans1.trend).Count; $x = $plot.X + ($i + 0.5) * $plot.Width / $n
  $ticks = @($trendBox.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::Group))) |
    Where-Object { $_.Current.Name -match '^(\d+(\.\d+)?)(bn|M|K)?$' -and $_.Current.BoundingRectangle.X -lt $plot.X } |
    ForEach-Object { $u = @{ 'bn' = 1e9; 'M' = 1e6; 'K' = 1e3; '' = 1 }[$Matches[3] + '']; [pscustomobject]@{ v = [double]$Matches[1] * $u; y = $_.Current.BoundingRectangle.Y + $_.Current.BoundingRectangle.Height / 2 } } |
    Sort-Object v)
  $a = $ticks[0]; $b = $ticks[-1]; $y = $a.y + ($v - $a.v) * ($b.y - $a.y) / ($b.v - $a.v)
  [pscustomobject]@{ Current = [pscustomobject]@{ BoundingRectangle = [System.Windows.Rect]::new($x - 1, $y - 1, 2, 2) } }
}
# I8a: the late table's own menu in the Data pane, opened through UI Automation (untimed), down to Refresh > Data
function Get-MenuItem($name) {
  for ($i = 0; $i -lt 40; $i++) {
    $it = $w.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::MenuItem))) | Where-Object { $_.Current.Name -eq $name } | Select-Object -First 1
    if ($it) { return $it }; Start-Sleep -Milliseconds 250 }
  throw "menu item $name not found"
}
function Open-LateRefresh {
  $row = $w.FindAll($TS::Descendants, (New-Cond $A::ControlTypeProperty ([System.Windows.Automation.ControlType]::TreeItem))) | Where-Object { $_.Current.Name -eq 'Table late' } | Select-Object -First 1
  $y = $row.Current.BoundingRectangle.Y
  $more = $w.FindAll($TS::Descendants, (New-Cond $A::NameProperty 'More options')) | Where-Object { [Math]::Abs($_.Current.BoundingRectangle.Y - $y) -lt 2 -and $_.Current.BoundingRectangle.X -gt $row.Current.BoundingRectangle.X } | Select-Object -First 1
  $more.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
  (Get-MenuItem 'Refresh').GetCurrentPattern([System.Windows.Automation.ExpandCollapsePattern]::Pattern).Expand()
}
$opening = [ordered]@{ kpi = (Get-Kpi); held = (Get-Held); bars = @(Get-Items $areaBox $LI).Count; days = (Get-DayCount) }
Write-Host "opening $($opening | ConvertTo-Json -Compress)"

$results = [ordered]@{}
foreach ($m in $Moves.Split(',')) {
  $runs = @()
  for ($r = 0; $r -lt $Reps; $r++) {
    switch ($m) {
      'I2' { $it = Get-Items $topBox $LI | Where-Object { $_.Current.Name -eq "$want" } | Select-Object -First 1
             $sig0 = Get-TilesSig
             $ms = Invoke-Move { Send-Mouse $it } { Test-TilesSettled { (Get-Kpi) -eq $want } $sig0 }; $v = Get-Kpi
             $sig1 = Get-TilesSig
             $c = Invoke-Move { Send-Mouse (Get-Items $topBox $LI | Where-Object { $_.Current.Name -eq "$want" } | Select-Object -First 1) } { Test-TilesSettled { (Get-Kpi) -eq $total } $sig1 }
             $runs += [ordered]@{ ms = $ms; kpi = $v; agree = ($ms -ne $null -and $v -eq $want); clear_ms = $c } }
      'I3' { $sig0 = Get-TilesSig
             $ms = Invoke-Move { Send-Mouse (Get-Bar) } { Test-TilesSettled { (Get-Kpi) -eq $total } $sig0 }; $v = Get-Kpi
             $sig1 = Get-TilesSig
             $c = Invoke-Move { Send-Mouse (Get-Bar) } { Test-TilesSettled { (Get-Kpi) -eq $total } $sig1 }
             $runs += [ordered]@{ ms = $ms; kpi = $v; agree = ($ms -ne $null -and $v -eq $total); clear_ms = $c } }
      'I4' { $i4 = Get-Answer 'I4'; $n = @($i4.days).Count
             $months = @($ans1.trend | ForEach-Object { [int]$_[0] }); $mi = [Array]::IndexOf($months, [int]$i4.period)
             $pt = Get-TrendPoint $mi ([double]$ans1.trend[$mi][1])
             $all = Get-DayCount
             $ms = Invoke-Move { Send-Mouse $pt } { (Get-DayCount) -eq $n }; $got = Get-DayCount
             $vals = @(Get-Items $daysBox $LI | Where-Object { $_.Current.Name -match '^-?\d' } | ForEach-Object { [int64]$_.Current.Name })
             $wantVals = @($i4.days | ForEach-Object { [int64]$_[1] })
             $sum = ($vals | Measure-Object -Sum).Sum
             $wantSum = ($wantVals | Measure-Object -Sum).Sum
             $c = Invoke-Move { Send-Mouse $pt } { (Get-DayCount) -eq $all }
             $valsMatch = ($vals.Count -eq $wantVals.Count) -and (($vals -join ',') -eq ($wantVals -join ','))
             $runs += [ordered]@{ ms = $ms; days = $got; days_sum = $sum; agree = ($ms -ne $null -and $c -ne $null -and $got -eq $n -and $sum -eq $wantSum -and $valsMatch); back_ms = $c; clear_ms = $c } }
      'I5' { $k = [double](Get-Answer 'I5').kpi[0]
             $sig0 = Get-TilesSig
             $ms = Invoke-Move { Send-Mouse (Get-Slicer $metricBox 'swap') } { Test-TilesSettled { $v = Get-Kpi; $v -ne $null -and [Math]::Abs($v - $k) -le 1e-6 } $sig0 }; $v = Get-Kpi
             $sig1 = Get-TilesSig
             $c = Invoke-Move { Send-Mouse (Get-Slicer $metricBox 'swap') } { Test-TilesSettled { (Get-Kpi) -eq $total } $sig1 }
             $runs += [ordered]@{ ms = $ms; kpi = $v; agree = ($ms -ne $null -and $v -ne $null -and [Math]::Abs($v - $k) -le 1e-6); clear_ms = $c } }
      'I6' { $bar = Get-Bar; $label = 'value' + ('{0:N2}' -f $want)
             $ms = Invoke-Move { Send-Mouse $bar -Hover; Send-Mouse $bar -Hover -dx 2 } {
                     @($w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'tooltip-row')) | Where-Object { $_.Current.Name -eq $label }).Count -gt 0 }
             $rows = @($w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'tooltip-row')) | ForEach-Object { $_.Current.Name })
             $tipPoints = @($w.FindAll($TS::Descendants, (New-Cond $A::ClassNameProperty 'tooltip-overlay')) | ForEach-Object { Get-Items $_ $LI }).Count
             Send-Mouse $kpiCard -Hover; Start-Sleep 1
             $runs += [ordered]@{ ms = $ms; rows = ($rows -join ' | '); tip_page_points = $tipPoints; agree = ($ms -ne $null -and $rows -contains $label) } }
      'I7' { $frames = Get-Answer 'I7'; $steps = @(); $ok = $true
             # Step through all 5 distinct as-of days (indices 3,2,1,0, then back to 4 = $frames.Count - 1)
             # so every single frame transitions from a different day and is timed.
             $order = @()
             for ($d = $frames.Count - 2; $d -ge 0; $d--) { $order += $d }
             $order += ($frames.Count - 1)
             foreach ($d in $order) {
               $f = $frames[$d]
               $sig0 = Get-AsofSig
               $ms = Invoke-Move { Send-Mouse (Get-Slicer $dayBox "$($f.day)") } {
                 (Get-Held) -eq [int64]$f.held -and (Get-AsofSig) -ne $sig0 -and (Test-AsofMatches $f)
               } 10000
               $h = Get-Held; Start-Sleep -Milliseconds 300
               $asofOk = Test-AsofMatches $f
               $rows = @(Get-Items $asofBox ([System.Windows.Automation.ControlType]::DataItem)).Count
               $steps += [ordered]@{ day = $f.day; ms = $ms; held = $h; asof_cells = $rows; asof_ok = $asofOk }
               if ($ms -eq $null -or $h -ne [int64]$f.held -or -not $asofOk) { $ok = $false } }
             $allTimed = (@($steps | Where-Object { $_.ms -eq $null }).Count -eq 0)
             $mss = @($steps | ForEach-Object { $_.ms })
             $runs += [ordered]@{ ms = $(if ($allTimed) { Get-Median $mss } else { $null }); steps = $steps; agree = ($ok -and $allTimed) } }
      'I8' { $a8 = [int64](Get-Answer 'I8').tiles.kpi[0]
             $refresh = $w.FindAll($TS::Descendants, (New-Cond $A::NameProperty 'Refresh')) | Where-Object { $_.Current.ClassName -match 'splitPrimaryButton' } | Select-Object -First 1
             Copy-Item $Late $Current -Force          # the late file lands (untimed)
             $sig0 = Get-TilesSig
             $ms = Invoke-Move { Send-Mouse $refresh } { Test-TilesSettled { (Get-Kpi) -eq $a8 } $sig0 } 7200000; $v = Get-Kpi
             Copy-Item $Empty $Current -Force         # back to the opening state (untimed)
             $sig1 = Get-TilesSig
             $c = Invoke-Move { Send-Mouse $refresh } { Test-TilesSettled { (Get-Kpi) -eq $total } $sig1 } 7200000
             $runs += [ordered]@{ ms = $ms; kpi = $v; agree = ($ms -ne $null -and $v -eq $a8); back_ms = $c } }
      'I8a' { # like for like with an incremental append: only the late table reloads (Data pane > late >
              # More options > Refresh > Data), as an incremental refresh would add just the new rows
              $a8 = [int64](Get-Answer 'I8').tiles.kpi[0]
              Copy-Item $Late $Current -Force          # the late file lands (untimed)
              $sig0 = Get-TilesSig
              Open-LateRefresh
              $item = Get-MenuItem 'Data'
              $ms = Invoke-Move { $item.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke() } { Test-TilesSettled { (Get-Kpi) -eq $a8 } $sig0 } 7200000; $v = Get-Kpi
              Copy-Item $Empty $Current -Force         # back to the opening state (untimed)
              $sig1 = Get-TilesSig
              Open-LateRefresh
              $item = Get-MenuItem 'Data'
              $c = Invoke-Move { $item.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke() } { Test-TilesSettled { (Get-Kpi) -eq $total } $sig1 } 7200000
              $runs += [ordered]@{ ms = $ms; kpi = $v; agree = ($ms -ne $null -and $v -eq $a8); back_ms = $c; how = 'late table only' } }
    }
    Write-Host "$m run $r $($runs[-1] | ConvertTo-Json -Compress -Depth 4)"
  }
  $ok = @($runs | Where-Object { $_.ms -ne $null } | ForEach-Object { $_.ms } | Sort-Object)
  $allComplete = ($runs.Count -eq $Reps -and $ok.Count -eq $Reps)
  $results[$m] = [ordered]@{ median_ms = $(if ($allComplete) { Get-Median $ok }); best_ms = $(if ($allComplete) { $ok[0] })
                             agree = ($allComplete -and @($runs | Where-Object { -not $_.agree }).Count -eq 0); runs = $runs }
}
[ordered]@{ pid = $ProcId; opening = $opening; moves = $results } | ConvertTo-Json -Depth 8 | Set-Content -Encoding ascii $Out
