SELECT con.conname AS name, con.contype AS kind, c.relname AS tbl, rc.relname AS ref_table,
(SELECT string_agg(a.attname, ',' ORDER BY k.ord) FROM unnest(con.conkey) WITH ORDINALITY k(num, ord)
 JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k.num) AS cols,
(SELECT string_agg(a.attname, ',' ORDER BY k.ord) FROM unnest(con.confkey) WITH ORDINALITY k(num, ord)
 JOIN pg_attribute a ON a.attrelid = con.confrelid AND a.attnum = k.num) AS ref_cols
FROM pg_constraint con JOIN pg_class c ON c.oid = con.conrelid JOIN pg_namespace n ON n.oid = c.relnamespace
LEFT JOIN pg_class rc ON rc.oid = con.confrelid WHERE n.nspname = :schema AND con.contype IN ('p','f')
ORDER BY con.conname
