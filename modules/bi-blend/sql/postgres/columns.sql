SELECT c.relname AS tbl, a.attname AS col, format_type(a.atttypid, a.atttypmod) AS native,
a.attnotnull AS nn, col_description(c.oid, a.attnum) AS "comment", a.attnum AS pos FROM pg_attribute a
JOIN pg_class c ON c.oid = a.attrelid JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE n.nspname = :schema AND a.attnum > 0 AND NOT a.attisdropped AND c.relkind IN ('r','v','m','p')
ORDER BY c.relname, a.attnum
