# Sunny Hollow semantic layer (invented for DERPYBase)

## Fields

- Eligibility[Member Months] = COUNTROWS(v_member_month)
- Eligibility[Region] = v_member_month.region
- Claims[ED Visits] = COUNTROWS(v_ed_visits)
- Claims[ED Visits per 1,000] = 1000 * [ED Visits] / [Member Months]
- Claims[Quarter ED Rate] = AVERAGEX(VALUES(v_member_month.month), [ED Visits per 1,000])
