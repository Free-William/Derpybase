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

### T06-10db3f

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
live AS (
  SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid
  FROM claims c
  JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v
  WHERE c.status = 'active' AND c.month BETWEEN '2026-01' AND '2026-03'
),
covered AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
),
paid_total AS (
  SELECT COALESCE(SUM(l.paid), 0) AS total
  FROM live l
  JOIN covered e ON e.member_id = l.member_id AND e.month = l.month
)
SELECT ROUND(p.total * 1.0 / (SELECT COUNT(*) FROM covered), 2) AS pmpm
FROM paid_total p;
````

### T06-75b3ae

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
cur AS (
  SELECT DISTINCT c.chain_id, c.member_id, c.month, c.paid
  FROM claims c
  JOIN newest n ON n.chain_id = c.chain_id AND c.version = n.v
  WHERE c.status = 'active' AND c.month BETWEEN '2026-01' AND '2026-03'
),
paid_ok AS (
  SELECT cur.paid FROM cur
  JOIN elig e ON e.member_id = cur.member_id AND e.month = cur.month
),
mm AS (
  SELECT COUNT(*) AS months FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND((SELECT SUM(CAST(paid AS REAL)) FROM paid_ok) / (SELECT months FROM mm), 2);
````

### T06-22f0b1

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
latest AS (
  SELECT c.* FROM claims c
  JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v
),
live AS (
  SELECT DISTINCT chain_id, version, member_id, month, paid
  FROM latest WHERE status = 'active'
),
covered AS (
  SELECT l.* FROM live l
  JOIN elig e ON e.member_id = l.member_id AND e.month = l.month
  WHERE l.month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT SUM(CAST(paid AS REAL)) FROM covered) * 1.0 /
  (SELECT COUNT(*) FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'),
  2) AS pmpm;
````

### T06-18210d

````
WITH newest AS (SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id),
live AS (SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid
         FROM claims c JOIN newest n ON n.chain_id = c.chain_id AND n.v = c.version
         WHERE c.status = 'active' AND c.month BETWEEN '2026-01' AND '2026-03'),
covered AS (SELECT l.* FROM live l JOIN elig e ON e.member_id = l.member_id AND e.month = l.month),
months AS (SELECT COUNT(*) AS n FROM (SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'))
SELECT ROUND(1.0 * (SELECT COALESCE(SUM(CAST(paid AS REAL)), 0) FROM covered) / (SELECT n FROM months), 2) AS pmpm;
````

### T06-e785f5

````
WITH latest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
newest AS (
  SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, CAST(c.paid AS REAL) AS paid, c.status
  FROM claims c
  JOIN latest l ON l.chain_id = c.chain_id AND l.v = c.version
),
live AS (
  SELECT * FROM newest
  WHERE chain_id NOT IN (SELECT chain_id FROM newest WHERE status = 'cancelled')
),
mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT COALESCE(SUM(l.paid), 0)
     FROM live l
     JOIN mm ON mm.member_id = l.member_id AND mm.month = l.month)
  / (SELECT COUNT(*) FROM mm),
  2) AS pmpm;
````

### T06-70fa88

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
live AS (
  SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid
  FROM claims c
  JOIN newest n ON n.chain_id = c.chain_id AND n.v = c.version
  WHERE c.status = 'active'
    AND c.month BETWEEN '2026-01' AND '2026-03'
),
covered AS (
  SELECT l.* FROM live l
  WHERE EXISTS (
    SELECT 1 FROM elig e
    WHERE e.member_id = l.member_id AND e.month = l.month
  )
),
mm AS (
  SELECT COUNT(DISTINCT member_id || '|' || month) AS n
  FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT SUM(CAST(paid AS REAL)) FROM covered) * 1.0 / (SELECT n FROM mm),
  2
) AS pmpm;
````

### T06-ba45b0

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS version
  FROM claims
  GROUP BY chain_id
),
latest AS (
  SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid, c.status
  FROM claims c
  JOIN newest n ON n.chain_id = c.chain_id AND n.version = c.version
),
counted AS (
  SELECT l.paid
  FROM latest l
  JOIN (SELECT DISTINCT member_id, month FROM elig) e
    ON e.member_id = l.member_id AND e.month = l.month
  WHERE l.status <> 'cancelled'
    AND l.month BETWEEN '2026-01' AND '2026-03'
),
mm AS (
  SELECT COUNT(*) AS n
  FROM (SELECT DISTINCT member_id, month FROM elig
        WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND(COALESCE((SELECT SUM(CAST(paid AS REAL)) FROM counted), 0) * 1.0
             / NULLIF((SELECT n FROM mm), 0), 2) AS pmpm;
````

### T06-9a52c6

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
kept AS (
  SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid
  FROM claims c
  JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v
  WHERE c.status <> 'cancelled'
    AND c.month BETWEEN '2026-01' AND '2026-03'
),
covered AS (
  SELECT k.* FROM kept k
  JOIN elig e ON e.member_id = k.member_id AND e.month = k.month
)
SELECT ROUND(
  COALESCE((SELECT SUM(CAST(paid AS REAL)) FROM covered), 0)
  / (SELECT COUNT(*) FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'),
  2) AS pmpm;
````

### T06-ad8740

````
WITH d AS (
  SELECT DISTINCT chain_id, version, member_id, month, CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT d.* FROM d
  WHERE d.version = (SELECT MAX(d2.version) FROM d d2 WHERE d2.chain_id = d.chain_id)
    AND NOT EXISTS (
      SELECT 1 FROM d d3
      WHERE d3.chain_id = d.chain_id AND d3.version = d.version AND d3.status = 'cancelled'
    )
),
mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT COALESCE(SUM(n.paid), 0) FROM newest n
     JOIN mm ON mm.member_id = n.member_id AND mm.month = n.month)
  * 1.0 / NULLIF((SELECT COUNT(*) FROM mm), 0),
  2) AS pmpm;
````

### T06-210c14

````
WITH d AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month,
         CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT chain_id, MAX(version) AS v FROM d GROUP BY chain_id
),
latest AS (
  SELECT d.* FROM d JOIN newest n ON n.chain_id = d.chain_id AND d.version = n.v
),
cur AS (
  SELECT * FROM latest
  WHERE chain_id NOT IN (SELECT chain_id FROM latest WHERE status = 'cancelled')
),
e AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  1.0 * (SELECT COALESCE(SUM(c.paid), 0)
         FROM cur c JOIN e ON e.member_id = c.member_id AND e.month = c.month)
  / (SELECT COUNT(*) FROM e), 2) AS pmpm;
````

### T06-f55522

````
WITH dedup AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month,
         CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT chain_id, MAX(version) AS version
  FROM dedup
  GROUP BY chain_id
),
kept AS (
  SELECT d.*
  FROM dedup d
  JOIN newest n ON n.chain_id = d.chain_id AND n.version = d.version
  WHERE d.status <> 'cancelled'
    AND d.month BETWEEN '2026-01' AND '2026-03'
    AND EXISTS (SELECT 1 FROM elig e WHERE e.member_id = d.member_id AND e.month = d.month)
),
mm AS (
  SELECT COUNT(*) AS n
  FROM (SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND(COALESCE((SELECT SUM(paid) FROM kept), 0) * 1.0 / (SELECT n FROM mm), 2) AS pmpm;
````

### T06-507a51

````
WITH dedup AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month,
         CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT d.*
  FROM dedup d
  JOIN (SELECT chain_id, MAX(version) AS v FROM dedup GROUP BY chain_id) m
    ON m.chain_id = d.chain_id AND m.v = d.version
),
em AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
),
paid AS (
  SELECT COALESCE(SUM(n.paid), 0) AS total
  FROM newest n
  JOIN em ON em.member_id = n.member_id AND em.month = n.month
  WHERE n.status <> 'cancelled'
)
SELECT ROUND(paid.total * 1.0 / (SELECT COUNT(*) FROM em), 2) AS pmpm
FROM paid;
````

### T06-690b35

````
WITH dedup AS (
  SELECT DISTINCT chain_id, version, member_id, month, paid, status
  FROM claims
),
newest AS (
  SELECT chain_id, MAX(CAST(version AS INTEGER)) AS v
  FROM dedup
  GROUP BY chain_id
),
live AS (
  SELECT d.*
  FROM dedup d
  JOIN newest n ON n.chain_id = d.chain_id AND CAST(d.version AS INTEGER) = n.v
  WHERE d.chain_id NOT IN (
    SELECT d2.chain_id FROM dedup d2
    JOIN newest n2 ON n2.chain_id = d2.chain_id AND CAST(d2.version AS INTEGER) = n2.v
    WHERE d2.status = 'cancelled'
  )
),
mm AS (
  SELECT COUNT(*) AS n
  FROM (SELECT DISTINCT member_id, month FROM elig
        WHERE month BETWEEN '2026-01' AND '2026-03')
),
paid AS (
  SELECT COALESCE(SUM(CAST(l.paid AS REAL)), 0) AS p
  FROM live l
  WHERE l.month BETWEEN '2026-01' AND '2026-03'
    AND EXISTS (SELECT 1 FROM elig e
                WHERE e.member_id = l.member_id AND e.month = l.month)
)
SELECT ROUND(paid.p / NULLIF(mm.n, 0), 2) AS pmpm
FROM paid, mm;
````

### T06-7ae7b1

````
WITH newest AS (SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id), live AS (SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid FROM claims c JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v WHERE c.status = 'active' AND c.month BETWEEN '2026-01' AND '2026-03'), paid_in AS (SELECT l.paid FROM live l JOIN elig e ON e.member_id = l.member_id AND e.month = l.month), months AS (SELECT COUNT(*) AS mm FROM elig WHERE month BETWEEN '2026-01' AND '2026-03') SELECT ROUND((SELECT COALESCE(SUM(CAST(paid AS REAL)), 0) FROM paid_in) * 1.0 / (SELECT mm FROM months), 2);
````

### T06-15bc6c

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
live AS (
  SELECT DISTINCT c.chain_id, c.member_id, c.month, c.paid
  FROM claims c
  JOIN newest n ON n.chain_id = c.chain_id AND n.v = c.version
  WHERE c.status = 'active' AND c.month BETWEEN '2026-01' AND '2026-03'
),
covered AS (
  SELECT l.paid FROM live l
  JOIN elig e ON e.member_id = l.member_id AND e.month = l.month
),
months AS (
  SELECT COUNT(*) AS n FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(COALESCE(SUM(CAST(covered.paid AS REAL)), 0) * 1.0 / (SELECT n FROM months), 2) AS pmpm FROM covered;
````

### T06-aa4bd1

````
WITH once AS (
  SELECT DISTINCT chain_id,
         CAST(version AS INTEGER) AS version,
         member_id, month,
         CAST(paid AS REAL) AS paid,
         status
  FROM claims
),
newest AS (
  SELECT o.*
  FROM once o
  WHERE o.version = (SELECT MAX(x.version) FROM once x WHERE x.chain_id = o.chain_id)
),
paid_total AS (
  SELECT COALESCE(SUM(n.paid), 0) AS total
  FROM newest n
  WHERE n.status <> 'cancelled'
    AND n.month BETWEEN '2026-01' AND '2026-03'
    AND EXISTS (SELECT 1 FROM elig e
                WHERE e.member_id = n.member_id AND e.month = n.month)
),
mm AS (
  SELECT COUNT(*) AS n
  FROM (SELECT DISTINCT member_id, month
        FROM elig
        WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND(paid_total.total / mm.n, 2) AS pmpm
FROM paid_total, mm;
````

### T06-a18e52

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
cur AS (
  SELECT DISTINCT c.chain_id, c.member_id, c.month, c.paid, c.status
  FROM claims c JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v
  WHERE c.status = 'active'
),
paid_claims AS (
  SELECT cur.paid FROM cur
  JOIN elig e ON e.member_id = cur.member_id AND e.month = cur.month
  WHERE cur.month BETWEEN '2026-01' AND '2026-03'
),
mm AS (
  SELECT COUNT(DISTINCT member_id || '|' || month) AS n FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND((SELECT SUM(paid) FROM paid_claims) * 1.0 / (SELECT n FROM mm), 2);
````

### T06-8d6a4e

````
WITH one_copy AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month,
         CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT o.*
  FROM one_copy o
  WHERE o.version = (SELECT MAX(o2.version) FROM one_copy o2 WHERE o2.chain_id = o.chain_id)
),
elig_window AS (
  SELECT DISTINCT member_id, month
  FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
),
paid_total AS (
  SELECT COALESCE(SUM(n.paid), 0) AS total
  FROM newest n
  JOIN elig_window e ON e.member_id = n.member_id AND e.month = n.month
  WHERE n.chain_id NOT IN (SELECT chain_id FROM newest WHERE LOWER(status) = 'cancelled')
)
SELECT ROUND(p.total / (SELECT COUNT(*) FROM elig_window), 2) AS pmpm
FROM paid_total p;
````

### T06-a1c663

````
WITH newest AS (SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id), live AS (SELECT DISTINCT c.chain_id, c.member_id, c.month, c.paid FROM claims c JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v WHERE c.status = 'active' AND c.month BETWEEN '2026-01' AND '2026-03'), covered AS (SELECT l.* FROM live l JOIN elig e ON e.member_id = l.member_id AND e.month = l.month) SELECT ROUND((SELECT COALESCE(SUM(CAST(paid AS REAL)), 0) FROM covered) / (SELECT COUNT(DISTINCT member_id || '|' || month) FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'), 2);
````

### T06-122dea

````
WITH newest AS (SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id), live AS (SELECT c.* FROM claims c JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v WHERE c.status = 'active'), dedup AS (SELECT DISTINCT chain_id, version, member_id, month, paid FROM live), covered AS (SELECT d.* FROM dedup d JOIN elig e ON e.member_id = d.member_id AND e.month = d.month WHERE d.month BETWEEN '2026-01' AND '2026-03'), mm AS (SELECT COUNT(*) AS n FROM elig WHERE month BETWEEN '2026-01' AND '2026-03') SELECT ROUND((SELECT SUM(CAST(paid AS REAL)) FROM covered) / (SELECT n FROM mm), 2);
````

### T06-f38abe

````
WITH uniq AS (SELECT DISTINCT chain_id, version, member_id, month, paid, status FROM claims),
newest AS (SELECT chain_id, MAX(version) AS v FROM uniq GROUP BY chain_id),
cur AS (SELECT u.* FROM uniq u JOIN newest n ON u.chain_id = n.chain_id AND u.version = n.v WHERE u.status = 'active'),
paid_in AS (SELECT c.paid FROM cur c WHERE c.month BETWEEN '2026-01' AND '2026-03' AND EXISTS (SELECT 1 FROM elig e WHERE e.member_id = c.member_id AND e.month = c.month)),
mm AS (SELECT COUNT(DISTINCT member_id || '|' || month) AS n FROM elig WHERE month BETWEEN '2026-01' AND '2026-03')
SELECT ROUND(CAST((SELECT SUM(paid) FROM paid_in) AS REAL) / (SELECT n FROM mm), 2);
````

### T06-8e7fc3

````
WITH newest AS (SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id),
kept AS (SELECT c.chain_id, c.member_id, c.month, CAST(c.paid AS REAL) AS paid FROM claims c JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v WHERE c.status <> 'cancelled' AND c.month BETWEEN '2026-01' AND '2026-03' GROUP BY c.chain_id, c.version),
in_elig AS (SELECT k.paid FROM kept k WHERE EXISTS (SELECT 1 FROM elig e WHERE e.member_id = k.member_id AND e.month = k.month))
SELECT ROUND((SELECT SUM(paid) FROM in_elig) * 1.0 / (SELECT COUNT(DISTINCT member_id || '|' || month) FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'), 2);
````

### T06-02c03f

````
WITH newest AS (
  SELECT chain_id, MAX(CAST(version AS INTEGER)) AS v
  FROM claims
  GROUP BY chain_id
),
latest AS (
  SELECT DISTINCT c.chain_id, CAST(c.version AS INTEGER) AS version, c.member_id, c.month,
         CAST(c.paid AS REAL) AS paid, c.status
  FROM claims c
  JOIN newest n ON n.chain_id = c.chain_id AND CAST(c.version AS INTEGER) = n.v
),
live AS (
  SELECT * FROM latest
  WHERE chain_id NOT IN (SELECT chain_id FROM latest WHERE status = 'cancelled')
),
mm AS (
  SELECT DISTINCT member_id, month
  FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT COALESCE(SUM(l.paid), 0.0)
     FROM live l
     JOIN mm ON mm.member_id = l.member_id AND mm.month = l.month)
  * 1.0 / (SELECT COUNT(*) FROM mm),
  2) AS pmpm;
````

### T06-c60b7b

````
WITH newest AS (
  SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id
),
live AS (
  SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid
  FROM claims c
  JOIN newest n ON n.chain_id = c.chain_id AND n.v = c.version
  WHERE c.status = 'active'
    AND c.month BETWEEN '2026-01' AND '2026-03'
),
counted AS (
  SELECT l.paid FROM live l
  JOIN elig e ON e.member_id = l.member_id AND e.month = l.month
)
SELECT ROUND(
  (SELECT COALESCE(SUM(CAST(paid AS REAL)), 0) FROM counted) * 1.0 /
  (SELECT COUNT(DISTINCT member_id || '|' || month) FROM elig
   WHERE month BETWEEN '2026-01' AND '2026-03'),
  2) AS pmpm;
````

### T06-40228a

````
WITH dedup AS (
  SELECT DISTINCT chain_id, version, member_id, month, paid, status
  FROM claims
),
newest AS (
  SELECT d.*
  FROM dedup d
  WHERE d.version = (SELECT MAX(x.version) FROM dedup x WHERE x.chain_id = d.chain_id)
),
paid_total AS (
  SELECT COALESCE(SUM(n.paid), 0) AS paid
  FROM newest n
  WHERE n.status <> 'cancelled'
    AND n.month BETWEEN '2026-01' AND '2026-03'
    AND EXISTS (SELECT 1 FROM elig e
                WHERE e.member_id = n.member_id AND e.month = n.month)
),
member_months AS (
  SELECT COUNT(*) AS mm
  FROM (SELECT DISTINCT member_id, month
        FROM elig
        WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND(1.0 * p.paid / NULLIF(m.mm, 0), 2) AS pmpm
FROM paid_total p, member_months m;
````

### T06-cc814b

````
WITH dedup AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month,
         CAST(paid AS REAL) AS paid, LOWER(TRIM(status)) AS status
  FROM claims
),
newest AS (
  SELECT d.*
  FROM dedup d
  WHERE d.version = (SELECT MAX(d2.version) FROM dedup d2 WHERE d2.chain_id = d.chain_id)
),
live_chains AS (
  SELECT chain_id FROM newest
  GROUP BY chain_id
  HAVING SUM(status = 'cancelled') = 0
),
el AS (
  SELECT DISTINCT member_id, month
  FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT COALESCE(SUM(n.paid), 0)
   FROM newest n
   JOIN live_chains l ON l.chain_id = n.chain_id
   JOIN el e ON e.member_id = n.member_id AND e.month = n.month)
  / NULLIF((SELECT COUNT(*) FROM el), 0)
, 2) AS pmpm;
````

### T06-10a0a3

````
WITH dedup AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month, CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT d.* FROM dedup d
  WHERE d.version = (SELECT MAX(CAST(c.version AS INTEGER)) FROM claims c WHERE c.chain_id = d.chain_id)
    AND NOT EXISTS (
      SELECT 1 FROM dedup x
      WHERE x.chain_id = d.chain_id AND x.version = d.version AND x.status = 'cancelled'
    )
),
mm AS (
  SELECT DISTINCT member_id, month FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT COALESCE(SUM(n.paid), 0) FROM newest n
     JOIN mm ON mm.member_id = n.member_id AND mm.month = n.month)
  / (SELECT COUNT(*) FROM mm), 2) AS pmpm;
````

### T06-205a0a

````
WITH d AS (
  SELECT DISTINCT chain_id, version, member_id, month, CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT d.* FROM d
  WHERE d.version = (SELECT MAX(d2.version) FROM d d2 WHERE d2.chain_id = d.chain_id)
),
kept AS (
  SELECT n.* FROM newest n
  WHERE NOT EXISTS (SELECT 1 FROM newest x WHERE x.chain_id = n.chain_id AND x.status = 'cancelled')
    AND n.month BETWEEN '2026-01' AND '2026-03'
    AND EXISTS (SELECT 1 FROM elig e WHERE e.member_id = n.member_id AND e.month = n.month)
),
mm AS (
  SELECT COUNT(*) AS n FROM (SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND((SELECT COALESCE(SUM(paid), 0) FROM kept) * 1.0 / NULLIF((SELECT n FROM mm), 0), 2) AS pmpm;
````

### T06-7d2630

````
WITH d AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month, CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT d.* FROM d
  WHERE d.version = (SELECT MAX(d2.version) FROM d AS d2 WHERE d2.chain_id = d.chain_id)
),
kept AS (
  SELECT n.* FROM newest AS n
  WHERE n.chain_id NOT IN (SELECT chain_id FROM newest WHERE status = 'cancelled')
    AND n.month BETWEEN '2026-01' AND '2026-03'
    AND EXISTS (SELECT 1 FROM elig AS e WHERE e.member_id = n.member_id AND e.month = n.month)
),
mm AS (
  SELECT COUNT(*) AS n FROM (SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND(COALESCE((SELECT SUM(paid) FROM kept), 0) / NULLIF((SELECT n FROM mm), 0), 2) AS pmpm;
````

### T06-df6f52

````
SELECT ROUND(
  (SELECT COALESCE(SUM(CAST(x.paid AS REAL)), 0) FROM (
     SELECT DISTINCT c.chain_id, c.version, c.member_id, c.month, c.paid
     FROM claims c
     JOIN (SELECT chain_id, MAX(CAST(version AS INTEGER)) AS v FROM claims GROUP BY chain_id) n
       ON n.chain_id = c.chain_id AND CAST(c.version AS INTEGER) = n.v
     WHERE c.status = 'active'
       AND c.month BETWEEN '2026-01' AND '2026-03'
       AND EXISTS (SELECT 1 FROM elig e WHERE e.member_id = c.member_id AND e.month = c.month)
  ) x) * 1.0
  / (SELECT COUNT(DISTINCT member_id || '|' || month) FROM elig WHERE month BETWEEN '2026-01' AND '2026-03'),
  2);
````

### T06-3bcaef

````
WITH dedup AS (
  SELECT DISTINCT chain_id, version, member_id, month, CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT chain_id, MAX(CAST(version AS INTEGER)) AS v
  FROM dedup
  GROUP BY chain_id
),
cur AS (
  SELECT d.*
  FROM dedup d
  JOIN newest n ON n.chain_id = d.chain_id AND n.v = CAST(d.version AS INTEGER)
  WHERE d.status <> 'cancelled'
),
mm AS (
  SELECT DISTINCT member_id, month
  FROM elig
  WHERE month BETWEEN '2026-01' AND '2026-03'
)
SELECT ROUND(
  (SELECT COALESCE(SUM(CAST(ROUND(c.paid * 100) AS INTEGER)), 0)
     FROM cur c
     JOIN mm ON mm.member_id = c.member_id AND mm.month = c.month) / 100.0
  / (SELECT COUNT(*) FROM mm),
  2) AS pmpm;
````

### T06-b3ead6

````
WITH newest AS (SELECT chain_id, MAX(version) AS v FROM claims GROUP BY chain_id), latest AS (SELECT c.* FROM claims c JOIN newest n ON c.chain_id = n.chain_id AND c.version = n.v), counted AS (SELECT DISTINCT chain_id, version, member_id, month, paid FROM latest WHERE status = 'active' AND month BETWEEN '2026-01' AND '2026-03'), paid_claims AS (SELECT k.paid FROM counted k WHERE EXISTS (SELECT 1 FROM elig e WHERE e.member_id = k.member_id AND e.month = k.month)), mm AS (SELECT COUNT(*) AS n FROM (SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03')) SELECT ROUND((SELECT COALESCE(SUM(paid), 0) FROM paid_claims) * 1.0 / (SELECT n FROM mm), 2);
````

### T06-218900

````
WITH dedup AS (
  SELECT DISTINCT chain_id, CAST(version AS INTEGER) AS version, member_id, month, CAST(paid AS REAL) AS paid, status
  FROM claims
),
newest AS (
  SELECT d.*
  FROM dedup d
  WHERE d.version = (SELECT MAX(CAST(c.version AS INTEGER)) FROM claims c WHERE c.chain_id = d.chain_id)
),
paid AS (
  SELECT COALESCE(SUM(n.paid), 0) AS total
  FROM newest n
  JOIN (SELECT DISTINCT member_id, month FROM elig) e
    ON e.member_id = n.member_id AND e.month = n.month
  WHERE n.status <> 'cancelled'
    AND n.month BETWEEN '2026-01' AND '2026-03'
),
mm AS (
  SELECT COUNT(*) AS n
  FROM (SELECT DISTINCT member_id, month FROM elig WHERE month BETWEEN '2026-01' AND '2026-03')
)
SELECT ROUND(paid.total / mm.n, 2) AS pmpm
FROM paid, mm;
````
