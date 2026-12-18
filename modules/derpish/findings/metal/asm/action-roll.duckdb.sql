-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s14_k, FALSE, s14_v FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    (c2 IS NOT NULL) AS s2_k,
    c2 AS s2_v,
    -- with stat: plus
    ((s0_k AND s1_k) AND coalesce((CAST(s0_v AS BIGINT) + s1_v) BETWEEN -2147483648 AND 2147483647, FALSE)) AS s3_k,
    CASE WHEN s3_k THEN (CAST(s0_v AS BIGINT) + s1_v) END AS s3_v,
    -- total: plus
    ((s3_k AND s2_k) AND coalesce((CAST(s3_v AS BIGINT) + s2_v) BETWEEN -2147483648 AND 2147483647, FALSE)) AS s4_k,
    CASE WHEN s4_k THEN (CAST(s3_v AS BIGINT) + s2_v) END AS s4_v,
    -- score: smaller of
    (s4_k AND TRUE) AS s5_k,
    CASE WHEN s5_k THEN least(s4_v, 10) END AS s5_v,
    (c3 IS NOT NULL) AS s6_k,
    c3 AS s6_v,
    (c4 IS NOT NULL) AS s7_k,
    c4 AS s7_v,
    -- over first: plus
    ((s6_k AND TRUE) AND coalesce((CAST(s6_v AS BIGINT) + 1) BETWEEN -2147483648 AND 2147483647, FALSE)) AS s8_k,
    CASE WHEN s8_k THEN (CAST(s6_v AS BIGINT) + 1) END AS s8_v,
    -- over second: plus
    ((s7_k AND TRUE) AND coalesce((CAST(s7_v AS BIGINT) + 1) BETWEEN -2147483648 AND 2147483647, FALSE)) AS s9_k,
    CASE WHEN s9_k THEN (CAST(s7_v AS BIGINT) + 1) END AS s9_v,
    -- beats first: at least
    (s5_k AND s8_k) AS s10_k,
    ((coalesce(s5_v >= s8_v, FALSE) AND s5_k) AND s8_k) AS s10_y,
    -- beats second: at least
    (s5_k AND s9_k) AS s11_k,
    ((coalesce(s5_v >= s9_v, FALSE) AND s5_k) AND s9_k) AS s11_y,
    -- with first: either
    ((s11_y AND TRUE) OR ((((NOT s11_y) AND s11_k) AND TRUE) AND TRUE)) AS s12_k,
    CASE WHEN s12_k THEN CASE WHEN s11_y THEN 2 ELSE 3 END END AS s12_v,
    -- without first: either
    ((s11_y AND TRUE) OR ((((NOT s11_y) AND s11_k) AND TRUE) AND TRUE)) AS s13_k,
    CASE WHEN s13_k THEN CASE WHEN s11_y THEN 3 ELSE 4 END END AS s13_v,
    -- answer: either
    ((s10_y AND s12_k) OR ((((NOT s10_y) AND s10_k) AND TRUE) AND s13_k)) AS s14_k,
    CASE WHEN s14_k THEN CASE WHEN s10_y THEN s12_v ELSE s13_v END END AS s14_v
  FROM t
)