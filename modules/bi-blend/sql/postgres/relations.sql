SELECT c.relname AS name, obj_description(c.oid, 'pg_class') AS "comment" FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = :schema AND c.relkind IN ('r','v','m','p')
ORDER BY c.relname
