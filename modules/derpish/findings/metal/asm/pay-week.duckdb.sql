-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s1_k, FALSE, s1_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    -- week: week of
    s0_k AS s1_k,
    CASE WHEN s1_k THEN (CAST(s0_v AS BIGINT) - ((CAST(s0_v AS BIGINT) + 3) % 7 + 7) % 7) END AS s1_v
  FROM t
)