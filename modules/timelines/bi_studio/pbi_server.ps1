# SPDX-License-Identifier: Apache-2.0
# Answers DAX and TMSL on Power BI Desktop's local engine, one JSON line in, one JSON line out.
# It uses the ADOMD client that ships with Power BI Desktop; nothing is installed.
# In:  {"kind":"dax"|"tmsl"|"catalog","q":"..."}   Out: {"ms":12.3,"rows":[[...],...]} or {"error":"..."}
param([int]$Port, [string]$Bin = 'C:\Program Files\Microsoft Power BI Desktop\bin')
$ErrorActionPreference = 'Stop'
try { Add-Type -Path (Join-Path $Bin 'Microsoft.PowerBI.AdomdClient.dll') -ErrorAction SilentlyContinue } catch { }
$inv = [Globalization.CultureInfo]::InvariantCulture
$cn = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port;Timeout=7200")
$cn.Open()

function Out-Value($v) {
    if ($null -eq $v -or $v -is [DBNull]) { return 'null' }
    if ($v -is [double] -or $v -is [single]) { return $v.ToString('R', $inv) }
    if ($v -is [decimal] -or $v -is [int64] -or $v -is [int32] -or $v -is [int16]) { return $v.ToString($inv) }
    if ($v -is [bool]) { if ($v) { return 'true' } else { return 'false' } }
    return '"' + ([string]$v).Replace('\', '\\').Replace('"', '\"') + '"'
}

while ($true) {
    $line = [Console]::In.ReadLine()
    if ($null -eq $line) { break }
    try {
        $req = $line | ConvertFrom-Json
        if ($req.kind -eq 'catalog') {
            $cats = @($cn.GetSchemaDataSet('DBSCHEMA_CATALOGS', $null).Tables[0].Rows | ForEach-Object { $_['CATALOG_NAME'] })
            if ($cats.Count) { $cn.ChangeDatabase($cats[0]) }
            [Console]::Out.WriteLine('{"rows":[[' + (($cats | ForEach-Object { Out-Value $_ }) -join ',') + ']]}')
            continue
        }
        $cmd = $cn.CreateCommand()
        $cmd.CommandTimeout = 7200
        $cmd.CommandText = $req.q
        $sw = [Diagnostics.Stopwatch]::StartNew()
        $rows = New-Object System.Collections.Generic.List[string]
        if ($req.kind -eq 'tmsl') {
            [void]$cmd.ExecuteNonQuery()
        } else {
            $rd = $cmd.ExecuteReader()
            while ($rd.Read()) {
                $cells = for ($i = 0; $i -lt $rd.FieldCount; $i++) { Out-Value $rd.GetValue($i) }
                $rows.Add('[' + ($cells -join ',') + ']')
            }
            $rd.Close()
        }
        $sw.Stop()
        [Console]::Out.WriteLine('{"ms":' + $sw.Elapsed.TotalMilliseconds.ToString('R', $inv) + ',"rows":[' + ($rows -join ',') + ']}')
    } catch {
        $msg = $_.Exception.Message.Replace('\', '\\').Replace('"', '\"').Replace("`r", ' ').Replace("`n", ' ')
        [Console]::Out.WriteLine('{"error":"' + $msg + '"}')
    }
}
$cn.Close()
