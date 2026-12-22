# SPDX-License-Identifier: Apache-2.0
# tableau-desktop-log moves on Tableau Desktop's I1 dashboard (tableau_desktop.py's workbook, already
# open), with no real mouse or keyboard. Tableau's marks are not in its accessibility tree, so:
#   - the Area sheet's bars are found in a capture of Tableau's own window (PrintWindow, which does not
#     need the screen), one bar per area in the I1 answer's order;
#   - a bar is clicked by posting mouse messages to Tableau's window (the real cursor does not move);
#   - the time is from the post until Tableau's log says "Finished rendering sheet: BI" (log time, same
#     clock), and the answer is read from Tableau's Data Guide ("Data in This Mark"), which is in the
#     accessibility tree, and compared with the DuckDB-agreed I1 answer.
#   I3 highlight: click the largest area's bar (as hyper_moves.py picks it); clicking it again clears it.
# Log lines are read for timing only and never copied out (Tableau's log carries account details).
# Usage: powershell -File tableau_ui_moves.ps1 -ProcId PID -Expected I1_CAPTURE.json -Out OUT.json [-Reps 5]
param([int]$ProcId, [string]$Expected, [string]$Out, [int]$Reps = 5)
Add-Type -AssemblyName System.Drawing, UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class TabWin {
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref POINT p);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
}
'@
$proc = Get-Process -Id $ProcId
$hwnd = $proc.MainWindowHandle
$log = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Tableau Repository\Logs\log.txt'
$ans = (Get-Content $Expected -Raw | ConvertFrom-Json).runs[0].answer
$areas = @($ans.area | ForEach-Object { , @([int]$_[0], [int64]$_[1]) })

function Get-Capture {
  $rc = New-Object TabWin+RECT; [void][TabWin]::GetWindowRect($hwnd, [ref]$rc)
  $bmp = New-Object Drawing.Bitmap ($rc.R - $rc.L), ($rc.B - $rc.T)
  $g = [Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc(); [void][TabWin]::PrintWindow($hwnd, $dc, 2); $g.ReleaseHdc($dc); $g.Dispose()
  , @($bmp, $rc)
}
function Test-Bar($c) { $c.B -gt 140 -and $c.R -lt 110 }
# bars: runs of bar colour down the column just right of the Area sheet's axis
$cap = Get-Capture; $bmp = $cap[0]; $rc = $cap[1]
$x0 = $null
for ($x = 250; $x -lt 400 -and -not $x0; $x++) { $n = 0; for ($y = 300; $y -lt 1000; $y += 3) { if (Test-Bar $bmp.GetPixel($x, $y)) { $n++ } }; if ($n -gt 100) { $x0 = $x + 2 } }
$bars = @(); $in = $false
for ($y = 300; $y -lt $bmp.Height - 50; $y++) {
  $isBar = Test-Bar $bmp.GetPixel($x0, $y)
  if ($isBar -and -not $in) { $s = $y; $in = $true }
  if (-not $isBar -and $in) { $in = $false; $bars += [int](($s + $y - 1) / 2) }
}
$bmp.Dispose()
if ($bars.Count -ne $areas.Count) { throw "found $($bars.Count) bars, the I1 answer has $($areas.Count) areas" }
$pick = $areas | Where-Object { $_[0] -ge 0 } | Sort-Object @{e = { -$_[1] } }, @{e = { $_[0] } } | Select-Object -First 1
$idx = [Array]::IndexOf(@($areas | ForEach-Object { $_[0] }), $pick[0])
$pt = New-Object TabWin+POINT; $pt.X = $rc.L + $x0 + 40; $pt.Y = $rc.T + $bars[$idx]
[void][TabWin]::ScreenToClient($hwnd, [ref]$pt)
$lp = [IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xffff))
function Send-Click { [void][TabWin]::PostMessage($hwnd, 0x0200, [IntPtr]0, $lp); [void][TabWin]::PostMessage($hwnd, 0x0201, [IntPtr]1, $lp); [void][TabWin]::PostMessage($hwnd, 0x0202, [IntPtr]0, $lp) }

function Wait-Render($from, $after) {
  # the first "Finished rendering sheet: BI" written after $after (a local DateTime), as ms from $after
  for ($i = 0; $i -lt 300; $i++) {
    Start-Sleep -Milliseconds 100
    $lines = Get-Content $log | Select-Object -Skip $from
    foreach ($l in $lines) {
      if ($l -match "`"pid`":$ProcId," -and $l -match 'Finished rendering sheet: BI' -and $l -match '"ts":"([^"]+)"') {
        $ts = [DateTime]::ParseExact($Matches[1], 'yyyy-MM-ddTHH:mm:ss.fff', $null)
        if ($ts -ge $after.AddMilliseconds(-1)) { return ($ts - $after).TotalMilliseconds }
      }
    }
  }
  $null
}
$A = [System.Windows.Automation.AutomationElement]; $T = [System.Windows.Automation.TreeScope]
$root = $A::FromHandle($hwnd)
function Get-MarkValue {
  # Data Guide's "Data in This Mark" lists the selected mark's fields as text
  $texts = @($root.FindAll($T::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text))) | ForEach-Object { $_.Current.Name })
  $i = [Array]::IndexOf($texts, 'paid_cents')
  if ($i -ge 0 -and $i + 1 -lt $texts.Count) { $texts[$i + 1] } else { $null }
}

$runs = @()
for ($i = 0; $i -lt $Reps; $i++) {
  $n0 = @(Get-Content $log).Count; $t0 = Get-Date; Send-Click
  $hi = Wait-Render $n0 $t0
  Start-Sleep 2
  $shown = Get-MarkValue
  $n0 = @(Get-Content $log).Count; $t0 = Get-Date; Send-Click
  $clear = Wait-Render $n0 $t0
  Start-Sleep 2
  $runs += [ordered]@{ highlight_ms = $hi; mark_paid_cents = $shown; clear_ms = $clear }
}
$want = '{0:N0}' -f $pick[1]
$hs = @($runs | ForEach-Object { $_.highlight_ms } | Where-Object { $_ -ne $null } | Sort-Object)
$cs = @($runs | ForEach-Object { $_.clear_ms } | Where-Object { $_ -ne $null } | Sort-Object)
$result = [ordered]@{
  bars = $bars.Count; i3_area = $pick[0]; i3_amount = $pick[1]; i3_expected = $want
  i3_agree = (@($runs | Where-Object { $_.mark_paid_cents -ne $want }).Count -eq 0)
  highlight_median_ms = if ($hs.Count) { $hs[[int][Math]::Floor($hs.Count / 2)] } else { $null }
  highlight_best_ms = if ($hs.Count) { $hs[0] } else { $null }
  clear_median_ms = if ($cs.Count) { $cs[[int][Math]::Floor($cs.Count / 2)] } else { $null }
  runs = $runs
}
$result | ConvertTo-Json -Depth 4 | Set-Content -Encoding ascii $Out
$result | ConvertTo-Json -Depth 4
