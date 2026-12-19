-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s4_k, FALSE, s4_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    -- last: later of
    (s0_k AND s1_k) AS s2_k,
    CASE WHEN s2_k THEN greatest(s0_v, s1_v) END AS s2_v,
    -- first: earlier of
    (s0_k AND s2_k) AS s3_k,
    CASE WHEN s3_k THEN least(s0_v, s2_v) END AS s3_v,
    -- grace: day before
    ((s3_k AND coalesce((CAST(s3_v AS BIGINT) - 1) BETWEEN -2147483648 AND 2147483647, FALSE)) AND coalesce(-719162 < s3_v, FALSE)) AS s4_k,
    CASE WHEN s4_k THEN (CAST(s3_v AS BIGINT) - 1) END AS s4_v
  FROM t
)