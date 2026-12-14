SELECT 'pk_' || m.name AS name, 'p' AS kind, m.name AS tbl, NULL AS ref_table,
       (SELECT group_concat(name, ',') FROM (SELECT p.name FROM pragma_table_info(m.name) p WHERE p.pk > 0 ORDER BY p.pk)) AS cols,
       NULL AS ref_cols
FROM sqlite_master m
WHERE m.type = 'table' AND m.name NOT LIKE 'sqlite_%' AND EXISTS (SELECT 1 FROM pragma_table_info(m.name) p WHERE p.pk > 0)
UNION ALL
SELECT 'fk_' || m.name || '_' || f.id AS name, 'f' AS kind, m.name AS tbl, f."table" AS ref_table,
       (SELECT group_concat(c, ',') FROM (SELECT g."from" AS c FROM pragma_foreign_key_list(m.name) g WHERE g.id = f.id ORDER BY g.seq)) AS cols,
       (SELECT group_concat(c, ',') FROM (SELECT g."to" AS c FROM pragma_foreign_key_list(m.name) g WHERE g.id = f.id ORDER BY g.seq)) AS ref_cols
FROM sqlite_master m JOIN pragma_foreign_key_list(m.name) f
WHERE m.type = 'table' AND m.name NOT LIKE 'sqlite_%' AND f.seq = 0
ORDER BY tbl, kind DESC, name
