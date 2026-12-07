-- eligibility: one row per member per enrolled month, with the region the member lived in that month
CREATE VIEW v_member_month AS
SELECT e.member_id, e.month, e.region
FROM eligibility e;

-- emergency department claims, with the member's region
CREATE VIEW v_ed_visits AS
SELECT c.claim_id, c.member_id, strftime('%Y-%m', c.paid_date) AS month, e.region
FROM claims c
JOIN eligibility e ON e.member_id = c.member_id
WHERE c.ed_flag = 1;
