-- Generated from DERPYBase Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s13_k, s13_y, NULL FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    (c2 IS NOT NULL) AS s2_k,
    c2 AS s2_v,
    -- die up: at least
    (s0_k AND TRUE) AS s3_k,
    ((coalesce(s0_v >= 1, FALSE) AND s0_k) AND TRUE) AS s3_y,
    -- die down: at least
    (TRUE AND s0_k) AS s4_k,
    ((coalesce(6 >= s0_v, FALSE) AND TRUE) AND s0_k) AS s4_y,
    -- first up: at least
    (s1_k AND TRUE) AS s5_k,
    ((coalesce(s1_v >= 1, FALSE) AND s1_k) AND TRUE) AS s5_y,
    -- first down: at least
    (TRUE AND s1_k) AS s6_k,
    ((coalesce(10 >= s1_v, FALSE) AND TRUE) AND s1_k) AS s6_y,
    -- second up: at least
    (s2_k AND TRUE) AS s7_k,
    ((coalesce(s2_v >= 1, FALSE) AND s2_k) AND TRUE) AS s7_y,
    -- second down: at least
    (TRUE AND s2_k) AS s8_k,
    ((coalesce(10 >= s2_v, FALSE) AND TRUE) AND s2_k) AS s8_y,
    -- die ok: either
    ((s3_y AND s4_k) OR ((((NOT s3_y) AND s3_k) AND TRUE) AND s3_k)) AS s9_k,
    ((s3_y AND s4_y) OR ((((NOT s3_y) AND s3_k) AND TRUE) AND s3_y)) AS s9_y,
    -- first ok: either
    ((s5_y AND s6_k) OR ((((NOT s5_y) AND s5_k) AND TRUE) AND s5_k)) AS s10_k,
    ((s5_y AND s6_y) OR ((((NOT s5_y) AND s5_k) AND TRUE) AND s5_y)) AS s10_y,
    -- second ok: either
    ((s7_y AND s8_k) OR ((((NOT s7_y) AND s7_k) AND TRUE) AND s7_k)) AS s11_k,
    ((s7_y AND s8_y) OR ((((NOT s7_y) AND s7_k) AND TRUE) AND s7_y)) AS s11_y,
    -- dice ok: either
    ((s10_y AND s11_k) OR ((((NOT s10_y) AND s10_k) AND TRUE) AND s10_k)) AS s12_k,
    ((s10_y AND s11_y) OR ((((NOT s10_y) AND s10_k) AND TRUE) AND s10_y)) AS s12_y,
    -- answer: either
    ((s9_y AND s12_k) OR ((((NOT s9_y) AND s9_k) AND TRUE) AND s9_k)) AS s13_k,
    ((s9_y AND s12_y) OR ((((NOT s9_y) AND s9_k) AND TRUE) AND s9_y)) AS s13_y
  FROM t
)