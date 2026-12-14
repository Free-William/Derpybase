SELECT constraint_name AS name, CASE constraint_type WHEN 'PRIMARY KEY' THEN 'p' ELSE 'f' END AS kind, table_name AS tbl,
       referenced_table AS ref_table, array_to_string(constraint_column_names, ',') AS cols,
       array_to_string(referenced_column_names, ',') AS ref_cols
FROM duckdb_constraints() WHERE schema_name = :schema AND constraint_type IN ('PRIMARY KEY', 'FOREIGN KEY')
ORDER BY constraint_name
