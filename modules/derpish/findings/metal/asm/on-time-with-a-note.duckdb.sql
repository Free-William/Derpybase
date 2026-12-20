-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s7_k, s7_y, NULL FROM (
  SELECT
    (c0 IS NOT NULL) AS s0_k,
    c0 AS s0_v,
    (c1 IS NOT NULL) AS s1_k,
    c1 AS s1_v,
    -- late: is before
    (s0_k AND s1_k) AS s2_k,
    ((coalesce(s0_v < s1_v, FALSE) AND s0_k) AND s1_k) AS s2_y,
    -- on time: not
    s2_k AS s3_k,
    (((NOT s2_y) AND s2_k) AND TRUE) AS s3_y,
    (c2 IS NOT NULL) AS s4_k,
    c2 AS s4_v,
    -- empty: is empty
    (s4_k OR coalesce(m2, FALSE)) AS s5_k,
    (coalesce(m2, FALSE) OR (coalesce(s4_v <= 1, FALSE) AND s4_k)) AS s5_y,
    -- has note: not
    s5_k AS s6_k,
    (((NOT s5_y) AND s5_k) AND TRUE) AS s6_y,
    -- ok: both
    (((s3_k AND s6_k) OR ((s3_k AND (NOT s3_y)) AND TRUE)) OR ((s6_k AND (NOT s6_y)) AND TRUE)) AS s7_k,
    (((s3_y AND s3_k) AND s6_y) AND s6_k) AS s7_y
  FROM t
)