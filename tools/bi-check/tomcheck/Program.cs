// SPDX-License-Identifier: Apache-2.0
// DERPYbase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// TOM check: load a TMDL folder or a .bim with Microsoft's own Tabular Object Model library,
// validate it, print a JSON summary, and optionally re-serialize it (TMDL <-> BIM).
using System.Text.Json;
using Microsoft.AnalysisServices.Tabular;

var path = args[0];
Database db = Directory.Exists(path)
    ? TmdlSerializer.DeserializeDatabaseFromFolder(path)
    : Microsoft.AnalysisServices.Tabular.JsonSerializer.DeserializeDatabase(File.ReadAllText(path));
var m = db.Model;
var errors = new List<string>();
try {
    var res = m.Validate();
    foreach (var e in res.Errors) errors.Add(e.Message);
} catch (Exception ex) { errors.Add("validate threw: " + ex.Message); }
var summary = new {
    database = db.Name, compatibility = db.CompatibilityLevel, culture = m.Culture,
    tables = m.Tables.Select(t => new {
        name = t.Name, description = t.Description, isHidden = t.IsHidden,
        columns = t.Columns.Where(c => c.Type != ColumnType.RowNumber).Select(c => new {
            name = c.Name, dataType = c.DataType.ToString(), description = c.Description,
            displayFolder = c.DisplayFolder, formatString = c.FormatString, isHidden = c.IsHidden,
            summarizeBy = c.SummarizeBy.ToString(), sortByColumn = c.SortByColumn?.Name,
            sourceColumn = (c as DataColumn)?.SourceColumn, dataCategory = c.DataCategory,
            annotations = c.Annotations.ToDictionary(a => a.Name, a => a.Value) }),
        measures = t.Measures.Select(x => new {
            name = x.Name, expression = x.Expression, description = x.Description,
            displayFolder = x.DisplayFolder, formatString = x.FormatString, isHidden = x.IsHidden,
            annotations = x.Annotations.ToDictionary(a => a.Name, a => a.Value) }),
        hierarchies = t.Hierarchies.Select(h => new { name = h.Name, displayFolder = h.DisplayFolder,
            levels = h.Levels.OrderBy(l => l.Ordinal).Select(l => l.Column?.Name ?? "?") }),
        partitions = t.Partitions.Select(p => p.SourceType.ToString()),
        annotations = t.Annotations.ToDictionary(a => a.Name, a => a.Value) }),
    relationships = m.Relationships.OfType<SingleColumnRelationship>().Select(r => new {
        name = r.Name, from = (r.FromTable?.Name ?? "?") + "." + (r.FromColumn?.Name ?? "?"), to = (r.ToTable?.Name ?? "?") + "." + (r.ToColumn?.Name ?? "?"),
        isActive = r.IsActive, fromCardinality = r.FromCardinality.ToString(), toCardinality = r.ToCardinality.ToString(),
        crossFilter = r.CrossFilteringBehavior.ToString() }),
    errors
};
Console.WriteLine(System.Text.Json.JsonSerializer.Serialize(summary, new JsonSerializerOptions { WriteIndented = true }));
if (args.Length > 2 && args[1] == "--to-bim") File.WriteAllText(args[2], Microsoft.AnalysisServices.Tabular.JsonSerializer.SerializeDatabase(db));
if (args.Length > 2 && args[1] == "--to-tmdl") TmdlSerializer.SerializeDatabaseToFolder(db, args[2]);
