-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s1_k, s1_y, NULL FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    -- empty: is empty
    (s0_k OR coalesce(m0, FALSE)) AS s1_k,
    (coalesce(m0, FALSE) OR (coalesce(s0_v <= 1, FALSE) AND s0_k)) AS s1_y
  FROM t
)