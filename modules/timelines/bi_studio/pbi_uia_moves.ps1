# SPDX-License-Identifier: Apache-2.0
# pbi-desktop-trace moves on Power BI Desktop's report, with no real mouse or keyboard. Run against a
# Power BI Desktop already showing the I1 report (pbi_model.write(visuals=True), saved with data).
#   I1 check: Power BI's visuals expose each data point to Windows UI Automation (as they do for screen
#   readers), so all bar values of "amt by area" and the card are read and compared with the DuckDB-agreed
#   I1 answer.
#   I3 highlight: the bar of the largest area (as hyper_moves.py picks it) is clicked by posting mouse
#   messages to the report pane's own window (the real cursor does not move, nothing else gets input),
#   and timed from the post until the card, which cross-filters, shows that area's amount; a second
#   click on the same bar clears it, timed until the total is back. The card is polled through UI
#   Automation; one poll is a few ms, so that is the resolution.
#   Why not UIA's own Select/Invoke on the bar: they work, but each call blocks about 2 s inside the
#   provider before Power BI acts on it, so they time the automation, not the report (recorded as
#   uia_select_ms for the record).
# Usage: powershell -File pbi_uia_moves.ps1 -ProcId PID -Expected I1_CAPTURE.json -Out OUT.json [-Reps 5]
param([int]$ProcId, [string]$Expected, [string]$Out, [int]$Reps = 5)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices; using System.Text;
public static class PbiWin {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr p, EnumProc f, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Auto)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [StructLayout(LayoutKind.Sequential)] public struct POINT { public int X, Y; }
  [DllImport("user32.dll")] public static extern bool ScreenToClient(IntPtr h, ref POINT p);
}
'@
$A = [System.Windows.Automation.AutomationElement]; $T = [System.Windows.Automation.TreeScope]; $P = [System.Windows.Automation.PropertyCondition]
$w = $A::RootElement.FindFirst($T::Children, (New-Object $P($A::ProcessIdProperty, $ProcId)))
$byName = New-Object $P($A::NameProperty, 'amt by area ')
$grp = $w.FindFirst($T::Descendants, $byName)
$bars = @($grp.FindAll($T::Descendants, (New-Object $P($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::ListItem))))
$ans = (Get-Content $Expected -Raw | ConvertFrom-Json).runs[0].answer
$want = @($ans.area | ForEach-Object { [int64]$_[1] })
$got = @($bars | ForEach-Object { [int64]$_.Current.Name })
$mismatch = @(0..([Math]::Max($want.Count, $got.Count) - 1) | Where-Object { $want[$_] -ne $got[$_] })

# the card's text element is replaced when it redraws, so hold its visual container and read the card inside it
$cardText = $w.FindAll($T::Descendants, (New-Object $P($A::ControlTypeProperty, [System.Windows.Automation.ControlType]::Text))) |
  Where-Object { $_.Current.Name -match '^[\d.]+bn$' } | Select-Object -First 1
$walk = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$box = $walk.GetParent($walk.GetParent($cardText))
$cardCond = New-Object $P($A::ClassNameProperty, 'card')
function Get-Card { $c = $box.FindFirst($T::Descendants, $cardCond); if ($c) { ($c.Current.Name -replace '^amt ', '') -replace '\.$', '' } }
$total = Get-Card

# the largest area with a county (area >= 0), ties to the lower area, as hyper_moves.py picks it
$pick = $ans.area | Where-Object { $_[0] -ge 0 } | Sort-Object @{e = { -[int64]$_[1] } }, @{e = { $_[0] } } | Select-Object -First 1
$bar = $bars[[Array]::IndexOf($got, [int64]$pick[1])]
$expectText = '{0:0.00}bn' -f ([int64]$pick[1] / 1e9)

# the report pane's render window: the visible Chromium widget whose accessibility tree holds the bar chart
$widgets = New-Object System.Collections.ArrayList
[void][PbiWin]::EnumChildWindows([IntPtr]$w.Current.NativeWindowHandle, {
    param($h, $l)
    $sb = New-Object Text.StringBuilder 256; [void][PbiWin]::GetClassName($h, $sb, 256)
    if ($sb.ToString() -eq 'Chrome_RenderWidgetHostHWND' -and [PbiWin]::IsWindowVisible($h)) { [void]$widgets.Add($h) }
    $true }, [IntPtr]::Zero)
$pane = $widgets | Where-Object { try { $A::FromHandle($_).FindFirst($T::Descendants, $byName) } catch { $null } } | Select-Object -First 1
if (-not $pane) { throw 'report pane window not found' }
$r = $bar.Current.BoundingRectangle
$pt = New-Object PbiWin+POINT; $pt.X = [int]($r.X + $r.Width / 2); $pt.Y = [int]($r.Y + $r.Height / 2)
[void][PbiWin]::ScreenToClient($pane, [ref]$pt)
$lp = [IntPtr](($pt.Y -shl 16) -bor ($pt.X -band 0xffff))
function Send-Click { [void][PbiWin]::PostMessage($pane, 0x0200, [IntPtr]0, $lp); [void][PbiWin]::PostMessage($pane, 0x0201, [IntPtr]1, $lp); [void][PbiWin]::PostMessage($pane, 0x0202, [IntPtr]0, $lp) }

$runs = @()
for ($i = 0; $i -lt $Reps; $i++) {
  $sw = [Diagnostics.Stopwatch]::StartNew(); Send-Click
  while ((Get-Card) -eq $total -and $sw.ElapsedMilliseconds -lt 30000) { }
  $hi = $sw.Elapsed.TotalMilliseconds; $shown = Get-Card
  Start-Sleep 2
  $sw = [Diagnostics.Stopwatch]::StartNew(); Send-Click
  while ((Get-Card) -ne $total -and $sw.ElapsedMilliseconds -lt 30000) { }
  $clear = $sw.Elapsed.TotalMilliseconds
  $runs += [ordered]@{ highlight_ms = [Math]::Round($hi, 1); card = $shown; clear_ms = [Math]::Round($clear, 1); card_after = (Get-Card) }
  Start-Sleep 2
}
# the UIA Select route, once, for the record
$sel = $bar.GetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern)
$sw = [Diagnostics.Stopwatch]::StartNew(); $sel.Select(); $uiaSelect = $sw.Elapsed.TotalMilliseconds
Start-Sleep 2; $sel.RemoveFromSelection(); Start-Sleep 2

$hiSorted = @($runs | ForEach-Object { $_.highlight_ms } | Sort-Object)
$clSorted = @($runs | ForEach-Object { $_.clear_ms } | Sort-Object)
$result = [ordered]@{
  bars = $got.Count; bars_expected = $want.Count; bar_mismatches = $mismatch.Count; card_total = $total
  i3_area = $pick[0]; i3_amount = [int64]$pick[1]; i3_card_expected = $expectText
  i3_agree = (@($runs | Where-Object { $_.card -ne $expectText -or $_.card_after -ne $total }).Count -eq 0)
  highlight_median_ms = $hiSorted[[int][Math]::Floor($hiSorted.Count / 2)]; highlight_best_ms = $hiSorted[0]
  clear_median_ms = $clSorted[[int][Math]::Floor($clSorted.Count / 2)]
  uia_select_ms = [Math]::Round($uiaSelect, 1); runs = $runs
}
$result | ConvertTo-Json -Depth 4 | Set-Content -Encoding ascii $Out
$result | ConvertTo-Json -Depth 4
