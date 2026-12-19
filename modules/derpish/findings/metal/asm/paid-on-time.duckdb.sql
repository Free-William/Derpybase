-- Generated from Derpish rows by findings/metal/to_sql.py. Change the rows, not this.
SELECT s3_k, s3_y, NULL FROM (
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
    (((NOT s2_y) AND s2_k) AND TRUE) AS s3_y
  FROM t
)