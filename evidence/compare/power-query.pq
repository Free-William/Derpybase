// Paste into a blank Power Query in Power BI Desktop.
// Return Pairs for observations alone. Return Checks for the configured comparison.
// K08 replays DuckDB observations. K09 uses synthetic rows only.
let
    Pairs = #table(type table [Catch=text, Expected=number, Actual=number], {
        {"K01",1,Number.From("1"="1.0")},
        {"K02",1,List.Count(List.Distinct({"straße","STRASSE"},Comparer.Ordinal))},
        {"K03",1,Number.From(#date(2026,6,30)<#date(2026,6,30))},
        {"K04",2,List.NonNullCount({1,null})},
        {"K05",0,Number.From(-1 < 0)},
        {"K06",0,Number.From(#date(2026,3,1)<#date(2026,3,2))},
        {"K07",1,Number.From(not (try DateTimeZone.FromText("2026-99-99T99:99Z"))[HasError])},
        {"K08",345587684,345101658},
        {"K09",0,List.Count(List.Select({[state="pending",access=true],[state="approved",access=true]},each [state]<>"approved" and [access]))}
    }),
    Checks = Table.SelectRows(Pairs, each [Expected] <> [Actual])
in
    Checks
