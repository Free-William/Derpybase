SELECT name, "comment" FROM (
  SELECT table_name AS name, "comment" FROM duckdb_tables() WHERE schema_name = :schema AND NOT internal
  UNION ALL
  SELECT view_name, "comment" FROM duckdb_views() WHERE schema_name = :schema AND NOT internal
) ORDER BY name
