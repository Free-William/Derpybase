# Metadata review: warehouse

Everything below is a proposal or a hold. Nothing here reaches Tableau until it's approved. To approve, run `python blend.py approve metadata.csv SUBJECT [ATTR]` (that appends a row; nothing is overwritten).

## Proposed (4 subjects)

- `measure:fct_inpatient.covered_charges_total`: formula = sum(fct_inpatient.covered_charges) (sum of an additive column)
- `measure:fct_inpatient.medicare_payments_total`: formula = sum(fct_inpatient.medicare_payments) (sum of an additive column)
- `measure:fct_inpatient.total_discharges_total`: formula = sum(fct_inpatient.total_discharges) (sum of an additive column)
- `measure:fct_inpatient.total_payments_total`: formula = sum(fct_inpatient.total_payments) (sum of an additive column)

## The database's own comments, kept (10)

- `column:dim_hospital.ccn`: CMS Certification Number, six characters, leading zeros kept.
- `column:dim_hospital.ruca_code`: Rural-Urban Commuting Area code of the hospital's ZIP.
- `column:fct_inpatient.avg_covered_charge`: CMS Avg_Submtd_Cvrd_Chrg: the hospital's average charge for the DRG. A list price, not what was paid.
- `column:fct_inpatient.avg_medicare_payment`: CMS Avg_Mdcr_Pymt_Amt: average Medicare paid.
- `column:fct_inpatient.avg_total_payment`: CMS Avg_Tot_Pymt_Amt: average paid to the hospital from all payers, patient share included.
- `column:fct_inpatient.covered_charges`: Avg_Submtd_Cvrd_Chrg x Tot_Dschrgs on the same line, so averages can be weighted by discharges.
- `column:fct_inpatient.medicare_payments`: Avg_Mdcr_Pymt_Amt x Tot_Dschrgs on the same line.
- `column:fct_inpatient.total_discharges`: CMS Tot_Dschrgs.
- `column:fct_inpatient.total_payments`: Avg_Tot_Pymt_Amt x Tot_Dschrgs on the same line.
- `table:fct_inpatient`: CMS Medicare Inpatient Hospitals by Provider and Service: one row per hospital, MS-DRG and year. Original Medicare (fee-for-service) only. CMS leaves out any hospital and DRG with fewer than 11 discharges.
