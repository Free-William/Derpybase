SELECT table_name AS tbl, column_name AS col, data_type AS native, NOT is_nullable AS nn, "comment", column_index AS pos
FROM duckdb_columns() WHERE schema_name = :schema AND NOT internal
ORDER BY table_name, column_index
