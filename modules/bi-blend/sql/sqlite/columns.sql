SELECT m.name AS tbl, p.name AS col, p.type AS native, p."notnull" AS nn, NULL AS "comment", p.cid AS pos
FROM sqlite_master m JOIN pragma_table_info(m.name) p
WHERE m.type IN ('table', 'view') AND m.name NOT LIKE 'sqlite_%'
ORDER BY m.name, p.cid
