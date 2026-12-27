-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s4_k, FALSE, s4_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    (c2 IS NOT NULL) AS s2_k,
    c2 AS s2_v,
    -- total: times
    ((s0_k AND s1_k) AND coalesce((CAST(s0_v AS BIGINT) * s1_v) BETWEEN -2147483648 AND 2147483647, FALSE)) AS s3_k,
    CASE WHEN s3_k THEN (CAST(s0_v AS BIGINT) * s1_v) END AS s3_v,
    -- per member: divided by
    ((s3_k AND s2_k) AND coalesce(CASE WHEN s2_v = 0 THEN FALSE ELSE CAST(s3_v AS BIGINT) % s2_v = 0 AND (CAST(s3_v AS BIGINT) // s2_v) BETWEEN -2147483648 AND 2147483647 END, FALSE)) AS s4_k,
    CASE WHEN s4_k THEN CASE WHEN s2_v <> 0 THEN CAST(s3_v AS BIGINT) // s2_v END END AS s4_v
  FROM t
)