# SPDX-License-Identifier: Apache-2.0
# Switch Power BI Desktop's own "Enable tracing" option (File > Options > Diagnostics) on or off
# through its Options dialog, with no mouse or keyboard: UI Automation opens File > Options and
# settings > Options, and the dialog's page (an embedded browser control) is reached through
# WM_HTML_GETOBJECT so the checkbox and OK are clicked in the page itself. The settings file that
# sits next to Power BI's saved credentials is never touched. Starts its own Power BI Desktop and
# closes it afterwards. Prints the checkbox state before and after.
# Usage: powershell -File pbi_tracing.ps1 -State on|off
param([ValidateSet('on', 'off')][string]$State = 'off')
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class IeDoc {
  [DllImport("user32.dll", CharSet=CharSet.Auto)] static extern uint RegisterWindowMessage(string s);
  [DllImport("user32.dll")] static extern IntPtr SendMessageTimeout(IntPtr h, uint m, IntPtr w, IntPtr l, uint f, uint t, out IntPtr r);
  [DllImport("oleacc.dll", PreserveSig=false)] [return: MarshalAs(UnmanagedType.Interface)] static extern object ObjectFromLresult(IntPtr l, [MarshalAs(UnmanagedType.LPStruct)] Guid iid, IntPtr w);
  public static object Get(IntPtr hwnd) { uint msg = RegisterWindowMessage("WM_HTML_GETOBJECT"); IntPtr r; SendMessageTimeout(hwnd, msg, IntPtr.Zero, IntPtr.Zero, 2, 5000, out r); if (r == IntPtr.Zero) return null; return ObjectFromLresult(r, new Guid("626FC520-A41E-11CF-A731-00A0C9082637"), IntPtr.Zero); }
}
'@
$A = [System.Windows.Automation.AutomationElement]; $T = [System.Windows.Automation.TreeScope]; $P = [System.Windows.Automation.PropertyCondition]
$exe = 'C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe'
$proc = Start-Process $exe -PassThru
function Get-Main { $A::RootElement.FindFirst($T::Children, (New-Object $P($A::ProcessIdProperty, $proc.Id))) }
function Find-Named($root, $name) { $root.FindFirst($T::Descendants, (New-Object $P($A::NameProperty, $name))) }
function Invoke-Element($e) {
  $pat = $null
  if ($e.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$pat)) { $pat.Invoke(); return }
  if ($e.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$pat)) { $pat.Select(); return }
  throw "no invoke or select pattern on [$($e.Current.Name)]"
}
function Wait-For($what, $test, $secs = 120) {
  for ($i = 0; $i -lt $secs; $i++) { $x = & $test; if ($x) { return $x }; Start-Sleep 1 }
  throw "timed out waiting for $what"
}
try {
  $file = Wait-For 'the File tab' { $w = Get-Main; if ($w) { Find-Named $w 'File' } }
  Invoke-Element $file
  Invoke-Element (Wait-For 'Options and settings' { Find-Named (Get-Main) 'Options and settings' } 30)
  $opt = Wait-For 'the Options button' { (Get-Main).FindAll($T::Descendants, (New-Object $P($A::NameProperty, 'Options'))) |
      Where-Object { $_.Current.ControlType.ProgrammaticName -eq 'ControlType.Button' } | Select-Object -First 1 } 30
  Invoke-Element $opt
  $ie = Wait-For 'the Options dialog' { (Get-Main).FindFirst($T::Descendants, (New-Object $P($A::ClassNameProperty, 'Internet Explorer_Server'))) } 30
  $doc = Wait-For 'the dialog page' { [IeDoc]::Get([IntPtr]$ie.Current.NativeWindowHandle) } 30
  $nav = Wait-For 'Diagnostics' { @($doc.getElementsByTagName('li')) | Where-Object { "$($_.innerText)".Trim() -eq 'Diagnostics' } | Select-Object -First 1 } 30
  $nav.click(); Start-Sleep 2
  $cb = Wait-For 'the tracing checkbox' { @($doc.getElementsByTagName('div')) | Where-Object { $_.getAttribute('role') -eq 'checkbox' -and "$($_.parentNode.innerText)".Trim() -eq 'Enable tracing' } | Select-Object -First 1 } 30
  $before = $cb.getAttribute('aria-checked')
  $want = if ($State -eq 'on') { 'true' } else { 'false' }
  if ($before -ne $want) { $cb.click(); Start-Sleep 1 }
  $after = $cb.getAttribute('aria-checked')
  $ok = @($doc.getElementsByTagName('div')) | Where-Object { "$($_.innerText)".Trim() -eq 'OK' -and $_.className -like '*o-action-button*' } | Select-Object -First 1
  $ok.click(); Start-Sleep 3
  "{0} tracing: before={1} after={2} at={3}" -f $State, $before, $after, (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
} finally {
  Start-Sleep 2
  Get-CimInstance Win32_Process -Filter "ParentProcessId=$($proc.Id)" | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
  Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
}
