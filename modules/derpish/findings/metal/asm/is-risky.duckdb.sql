-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s0_k, s0_y, NULL FROM (
  SELECT
    -- answer: is one of
    ((c0 IS NOT NULL) OR coalesce(m0, FALSE)) AS s0_k,
    (coalesce(c0 IN (2, 3), FALSE) AND (c0 IS NOT NULL)) AS s0_y
  FROM t
)