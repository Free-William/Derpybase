-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s1_k, s1_y, NULL FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    -- yes: always
    TRUE AS s1_k,
    TRUE AS s1_y
  FROM t
)