-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s4_k, FALSE, s4_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    -- last: later of
    (s0_k AND s1_k) AS s2_k,
    greatest(s0_v, s1_v) AS s2_v,
    -- first: earlier of
    (s0_k AND s2_k) AS s3_k,
    least(s0_v, s2_v) AS s3_v,
    -- grace: day before
    (s3_k AND coalesce((CAST(s3_v AS BIGINT) - 1) BETWEEN -2147483648 AND 2147483647, FALSE)) AS s4_k,
    (CAST(s3_v AS BIGINT) - 1) AS s4_v
  FROM t
)