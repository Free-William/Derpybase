SELECT constraint_name AS name, CASE constraint_type WHEN 'PRIMARY KEY' THEN 'p' ELSE 'f' END AS kind, table_name AS tbl,
       referenced_table AS ref_table, CAST(to_json(constraint_column_names) AS VARCHAR) AS cols,
       CASE WHEN referenced_column_names IS NULL OR len(referenced_column_names) = 0 THEN NULL
            ELSE CAST(to_json(referenced_column_names) AS VARCHAR) END AS ref_cols
FROM duckdb_constraints() WHERE schema_name = :schema AND constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
ORDER BY constraint_name
