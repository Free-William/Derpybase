-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s2_k, FALSE, s2_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    -- larger: larger of
    (s0_k AND s1_k) AS s2_k,
    CASE WHEN s2_k THEN greatest(s0_v, s1_v) END AS s2_v
  FROM t
)