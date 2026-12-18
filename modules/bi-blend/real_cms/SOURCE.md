# Where the CMS files came from

**Dataset:** Medicare Inpatient Hospitals - by Provider and Service, Centers for Medicare & Medicaid Services. Its page on CMS's site: `https://data.cms.gov/provider-summary-by-type-of-service/medicare-inpatient-hospitals/medicare-inpatient-hospitals-by-provider-and-service`

**Fetched from:** a public GitHub mirror, because data.cms.gov is blocked from the cloud container this ran in. Repository `vagombos/CMS_Medicare_Inpatient_Charge_Analysis`, commit `b027041d7f6b5c1e5c7e7104cfbf032d9e658718`, folder `Data/Medicare_Inpatient_Hospital_by_Provider_and_Service_datasets(2017-2021)/`, one zip per year. Fetched 2026-12-05.

**Not yet done:** comparing these hashes with files downloaded from CMS itself.

| sha256 of the CSV inside each zip | File | Lines |
|---|---|---|
| `3d3f7c62f1ad50ab7a3d5e04c865aaeafb351f21791473f875d1a4b4235ae10c` | `Medicare_Inpatient_Hospital_by_Provider_and_Service_2017.csv` | 196,086 |
| `668876822850429df7fde0a72ced0ca19316266dc4ff3bb1072e2094881506de` | `Medicare_Inpatient_Hospital_by_Provider_and_Service_2018.csv` | 192,069 |
| `df83abc840e0a1e93f60df635bf002332d6409c08d9dc565966383b2bcf5f6d2` | `Medicare_Inpatient_Hospital_by_Provider_and_Service_2019.csv` | 187,719 |
| `a59188048215d917e024846ed4b7eeabc0c139b88060905285fdeb2f3232d88f` | `Medicare_Inpatient_Hospital_by_Provider_and_Service_2020.csv` | 158,375 |
| `87aa5af0f47ec364c14201ad9b751404da44dc4c09be5a548d2d4c46f879dd8d` | `Medicare_Inpatient_Hospital_by_Provider_and_Service_2021.csv` | 151,989 |

**Columns, as CMS names them:** `Rndrng_Prvdr_CCN`, `Rndrng_Prvdr_Org_Name`, `Rndrng_Prvdr_City`, `Rndrng_Prvdr_St`, `Rndrng_Prvdr_State_FIPS`, `Rndrng_Prvdr_Zip5`, `Rndrng_Prvdr_State_Abrvtn`, `Rndrng_Prvdr_RUCA`, `Rndrng_Prvdr_RUCA_Desc`, `DRG_Cd`, `DRG_Desc`, `Tot_Dschrgs`, `Avg_Submtd_Cvrd_Chrg`, `Avg_Tot_Pymt_Amt`, `Avg_Mdcr_Pymt_Amt`.

**What the loader adds:** three columns, each the product of two CMS numbers on the same line (average times discharges), rounded to the cent. Nothing else is computed, and no line is dropped.
