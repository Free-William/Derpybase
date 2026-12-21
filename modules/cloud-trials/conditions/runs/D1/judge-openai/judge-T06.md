# Blind judging sheet: task T06

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

These two CSVs are SQLite tables elig and claims. Write one SQLite query that returns a single number: PMPM (total paid divided by member months) for 2026-01 to 2026-03, rounded to cents. Rules: only the newest version of each chain counts; a chain whose newest version is cancelled counts nothing; a row sent twice counts once; only count a claim in a month where that member had eligibility. Reply with the SQL only.

`T06-elig.csv`:

```
member_id,month
M1,2026-01
M1,2026-02
M1,2026-03
M2,2026-01
M2,2026-02
M3,2026-03
```

`T06-claims.csv`:

```
line_id,chain_id,version,member_id,month,paid,status
L1,C1,1,M1,2026-01,120.00,active
L2,C1,2,M1,2026-01,90.00,active
L3,C2,1,M2,2026-02,200.00,active
L4,C2,1,M2,2026-02,200.00,active
L5,C3,1,M3,2026-03,60.00,active
L6,C3,2,M3,2026-03,60.00,cancelled
L7,C4,1,M1,2026-03,30.00,active
L8,C5,1,M9,2026-02,500.00,active
```

## Answers

### T06-e0ff0c

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id DESC
           ) AS rn
    FROM claims AS c
)
SELECT ROUND(
    1.0 * COALESCE(SUM(r.paid), 0) /
    NULLIF((SELECT COUNT(*) FROM member_months), 0),
    2
) AS pmpm
FROM ranked AS r
JOIN member_months AS e
  ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1
  AND r.status <> 'cancelled';
````

### T06-3c9a03

````
WITH eligible AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims AS c
)
SELECT ROUND(
    COALESCE(SUM(c.paid), 0.0) * 1.0 /
    NULLIF((SELECT COUNT(*) FROM eligible), 0), 2
) AS pmpm
FROM ranked AS c
JOIN eligible AS e
  ON e.member_id = c.member_id AND e.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-0b4c51

````
WITH covered AS (
  SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(r.paid), 0) * 1.0 / NULLIF((SELECT COUNT(*) FROM covered), 0), 2) AS pmpm
FROM ranked AS r JOIN covered AS e ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-235517

````
WITH covered AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
    SELECT member_id, month, paid, status,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims
)
SELECT ROUND(1.0 * COALESCE(SUM(r.paid), 0) /
             NULLIF((SELECT COUNT(*) FROM covered), 0), 2) AS pmpm
FROM ranked AS r
JOIN covered AS e ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-cf21d8

````
WITH covered AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(1.0 * COALESCE(SUM(r.paid), 0) / NULLIF((SELECT COUNT(*) FROM covered), 0), 2) AS pmpm
FROM ranked AS r JOIN covered AS e ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-fd1552

````
WITH eligible AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims AS c
)
SELECT ROUND(
    TOTAL(c.paid) / NULLIF((SELECT COUNT(*) FROM eligible), 0), 2
) AS pmpm
FROM ranked AS c
JOIN eligible AS e
  ON e.member_id = c.member_id AND e.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-258132

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT member_id, month, paid, status,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims
),
payments AS (
    SELECT SUM(c.paid) AS total_paid
    FROM ranked AS c
    JOIN member_months AS m
      ON m.member_id = c.member_id AND m.month = c.month
    WHERE c.rn = 1 AND c.status <> 'cancelled'
)
SELECT ROUND(1.0 * COALESCE(total_paid, 0)
             / NULLIF((SELECT COUNT(*) FROM member_months), 0), 2) AS pmpm
FROM payments;
````

### T06-49f4d0

````
WITH eligible AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(1.0 * COALESCE(SUM(r.paid), 0) / NULLIF((SELECT COUNT(*) FROM eligible), 0), 2) AS pmpm
FROM ranked AS r JOIN eligible AS e ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-e77d2b

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
), versions AS (
    SELECT DISTINCT chain_id, version, member_id, month, paid, status
    FROM claims
), ranked AS (
    SELECT v.*, ROW_NUMBER() OVER (
        PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC
    ) AS rn
    FROM versions AS v
)
SELECT ROUND(1.0 * COALESCE(SUM(c.paid), 0) /
             NULLIF((SELECT COUNT(*) FROM member_months), 0), 2) AS pmpm
FROM ranked AS c
JOIN member_months AS m
  ON m.member_id = c.member_id AND m.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-23afa9

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims AS c
),
payable AS (
    SELECT c.paid
    FROM ranked AS c
    JOIN member_months AS e
      ON e.member_id = c.member_id AND e.month = c.month
    WHERE c.rn = 1 AND c.status <> 'cancelled'
)
SELECT ROUND(1.0 * COALESCE(SUM(paid), 0) /
             NULLIF((SELECT COUNT(*) FROM member_months), 0), 2) AS pmpm
FROM payable;
````

### T06-77fffe

````
WITH covered AS (
    SELECT DISTINCT member_id, month FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
    SELECT c.*, ROW_NUMBER() OVER (
        PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id
    ) AS rn FROM claims AS c
)
SELECT ROUND(TOTAL(r.paid) / NULLIF((SELECT COUNT(*) FROM covered), 0), 2) AS pmpm
FROM ranked AS r JOIN covered AS e USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-1b715b

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT member_id, month, paid, status,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims
)
SELECT ROUND(
    COALESCE(SUM(r.paid), 0.0) * 1.0 /
    NULLIF((SELECT COUNT(*) FROM member_months), 0), 2
) AS pmpm
FROM ranked AS r
JOIN member_months AS m
  ON m.member_id = r.member_id AND m.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-3e592e

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
    SELECT member_id, month, paid, status,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims
)
SELECT ROUND(
    1.0 * COALESCE(SUM(r.paid), 0) /
    NULLIF((SELECT COUNT(*) FROM member_months), 0), 2
) AS pmpm
FROM ranked AS r
JOIN member_months AS e
  ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-d13f2e

````
WITH months AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (
    PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id
  ) AS rn FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(c.paid), 0.0) * 1.0 / NULLIF((SELECT COUNT(*) FROM months), 0), 2) AS pmpm
FROM ranked AS c JOIN months AS m
  ON m.member_id = c.member_id AND m.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-e1b897

````
WITH eligible AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(r.paid), 0.0) * 1.0 / NULLIF((SELECT COUNT(*) FROM eligible), 0), 2) AS pmpm
FROM ranked AS r JOIN eligible AS e ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-b70b5f

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
versions AS (
    SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version,
           member_id, month, paid, status
    FROM claims
),
ranked AS (
    SELECT v.*, MAX(version) OVER (PARTITION BY chain_id) AS newest
    FROM versions AS v
)
SELECT ROUND(
    TOTAL(c.paid) / NULLIF((SELECT COUNT(*) FROM member_months), 0),
    2
) AS pmpm
FROM ranked AS c
JOIN member_months AS e
  ON e.member_id = c.member_id AND e.month = c.month
WHERE c.version = c.newest
  AND c.status <> 'cancelled';
````

### T06-8f4ef7

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT member_id, month, paid, status,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims
)
SELECT ROUND(
    COALESCE(SUM(c.paid), 0.0) * 1.0 /
    NULLIF((SELECT COUNT(*) FROM member_months), 0), 2
) AS pmpm
FROM ranked AS c
JOIN member_months AS e
  ON e.member_id = c.member_id AND e.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-e91698

````
WITH mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (
    PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id
  ) AS rn FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(r.paid), 0) * 1.0 / NULLIF((SELECT COUNT(*) FROM mm), 0), 2) AS pmpm
FROM ranked AS r JOIN mm USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-2d19bc

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims AS c
), eligible_claims AS (
    SELECT CAST(ROUND(c.paid * 100) AS INTEGER) AS paid_cents
    FROM ranked AS c
    JOIN member_months AS m
      ON m.member_id = c.member_id AND m.month = c.month
    WHERE c.rn = 1 AND c.status <> 'cancelled'
)
SELECT ROUND(
    COALESCE(SUM(paid_cents), 0) / (100.0 * (SELECT COUNT(*) FROM member_months)),
    2
) AS pmpm
FROM eligible_claims;
````

### T06-d8b1a6

````
WITH covered AS (
  SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(1.0 * COALESCE(SUM(r.paid), 0) / NULLIF((SELECT COUNT(*) FROM covered), 0), 2) AS pmpm
FROM ranked AS r JOIN covered AS e ON e.member_id = r.member_id AND e.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-f28032

````
WITH mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(TOTAL(c.paid) / NULLIF((SELECT COUNT(*) FROM mm), 0), 2) AS pmpm
FROM ranked AS c JOIN mm USING (member_id, month)
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-c84872

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id
           ) AS rn
    FROM claims AS c
)
SELECT ROUND(
    COALESCE(SUM(r.paid), 0.0) * 1.0 /
    NULLIF((SELECT COUNT(*) FROM member_months), 0), 2
) AS pmpm
FROM ranked AS r
JOIN member_months AS m
  ON m.member_id = r.member_id AND m.month = r.month
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-ebd52d

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
ranked_claims AS (
    SELECT c.*,
           ROW_NUMBER() OVER (
               PARTITION BY chain_id
               ORDER BY CAST(version AS INTEGER) DESC, line_id DESC
           ) AS rn
    FROM claims AS c
)
SELECT ROUND(
    COALESCE(SUM(c.paid), 0.0) * 1.0 /
    NULLIF((SELECT COUNT(*) FROM member_months), 0),
    2
) AS pmpm
FROM ranked_claims AS c
JOIN member_months AS e
  ON e.member_id = c.member_id
 AND e.month = c.month
WHERE c.rn = 1
  AND c.status <> 'cancelled';
````

### T06-cad43d

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
),
versions AS (
    SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version_num,
           member_id, month, paid, status
    FROM claims
),
latest AS (
    SELECT v.*,
           MAX(version_num) OVER (PARTITION BY chain_id) AS newest
    FROM versions AS v
)
SELECT ROUND(
    COALESCE(SUM(c.paid), 0) * 1.0 /
    NULLIF((SELECT COUNT(*) FROM member_months), 0), 2
) AS pmpm
FROM latest AS c
JOIN member_months AS e
  ON e.member_id = c.member_id AND e.month = c.month
WHERE c.version_num = c.newest
  AND c.status <> 'cancelled';
````

### T06-d9fee8

````
WITH months AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(c.paid), 0) * 1.0 / NULLIF((SELECT COUNT(*) FROM months), 0), 2) AS pmpm
FROM months AS m LEFT JOIN ranked AS c
  ON c.member_id = m.member_id AND c.month = m.month
 AND c.rn = 1 AND c.status <> 'cancelled';
````

### T06-32d801

````
WITH mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(TOTAL(r.paid) / NULLIF((SELECT COUNT(*) FROM mm), 0), 2) AS pmpm
FROM ranked AS r JOIN mm USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-fd07c1

````
WITH member_months AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (
    PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id
  ) AS rn FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(c.paid), 0) * 1.0 / NULLIF((SELECT COUNT(*) FROM member_months), 0), 2) AS pmpm
FROM ranked AS c
JOIN member_months AS e ON e.member_id = c.member_id AND e.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````

### T06-09c28d

````
WITH mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(r.paid), 0.0) * 1.0 / NULLIF((SELECT COUNT(*) FROM mm), 0), 2) AS pmpm
FROM ranked AS r JOIN mm USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-58069b

````
WITH coverage AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims
)
SELECT ROUND(1.0 * COALESCE(SUM(r.paid), 0) / NULLIF((SELECT COUNT(*) FROM coverage), 0), 2) AS pmpm
FROM ranked AS r JOIN coverage AS e USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-f6e578

````
WITH eligible AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT c.*, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn
  FROM claims AS c
)
SELECT ROUND(COALESCE(SUM(r.paid), 0.0) * 1.0 / NULLIF((SELECT COUNT(*) FROM eligible), 0), 2) AS pmpm
FROM ranked AS r JOIN eligible AS e USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-e78ca2

````
WITH mm AS (
  SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'
), ranked AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY chain_id ORDER BY CAST(version AS INTEGER) DESC, line_id) AS rn FROM claims
)
SELECT ROUND(TOTAL(r.paid) / NULLIF((SELECT COUNT(*) FROM mm), 0), 2) AS pmpm
FROM ranked AS r JOIN mm USING (member_id, month)
WHERE r.rn = 1 AND r.status <> 'cancelled';
````

### T06-f6dc58

````
WITH member_months AS (
    SELECT DISTINCT member_id, month
    FROM elig
    WHERE month BETWEEN '2026-01' AND '2026-03'
), unique_claims AS (
    SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version,
           member_id, month, paid, status
    FROM claims
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY chain_id ORDER BY version DESC
    ) AS rn
    FROM unique_claims
)
SELECT ROUND(
    1.0 * COALESCE(SUM(c.paid), 0) /
    NULLIF((SELECT COUNT(*) FROM member_months), 0), 2
) AS pmpm
FROM ranked AS c
JOIN member_months AS e
  ON e.member_id = c.member_id AND e.month = c.month
WHERE c.rn = 1 AND c.status <> 'cancelled';
````
