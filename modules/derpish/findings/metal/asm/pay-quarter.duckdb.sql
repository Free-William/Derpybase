-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s1_k, FALSE, s1_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    -- quarter: quarter of
    s0_k AS s1_k,
    CASE WHEN s1_k THEN (year(DATE '1970-01-01' + CAST(s0_v AS INTEGER)) * 4 + quarter(DATE '1970-01-01' + CAST(s0_v AS INTEGER)) - 1) END AS s1_v
  FROM t
)