# Derpy blind sample

Run from data/examples/gearwell on the challenge branch. Set M to the local Gearwell metadata shelf and D to an empty, writable absolute path. The normal build does not call the additional planter. The candidate rules are evaluated separately against the saved database in read-only mode.

```sh
export D M
python3 blind_sample.py --meta "$M" --out "$D/sample"
cmp "$D/ledger.csv" blind_evidence/ledger.csv
python3 pipeline/run.py --no-admit --staging "$D/sample/staging" --answer "$D/sample/answer_key" --work "$D/etl" --meta "$M"
python3 pipeline/reality/reality.py trace --work "$D/etl" --answer "$D/sample/answer_key" --out "$D/etl.json" --per-rule 1000
python3 build.py --meta "$M" --out "$D/base"
cp blind_evidence/rules.csv "$D/"
(cd "$D" && python3 "$OLDPWD/blind_evidence/audit.py" && python3 "$OLDPWD/blind_evidence/compare.py")
```

The ledger lists six review targets and one negative control. The trace reader only maps claim IDs beginning with R. Use claim_versions to link the D IDs to current chains before counting hits. CD01 is an intentionally narrow proof of coverage for five diagnosis pairs. CD02 compares fully specified blood groups on separate unadjusted originals for one member and day, including originals grouped into one chain. Neither rule adjudicates claims.
