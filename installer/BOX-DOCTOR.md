# Box Doctor Rows (`W18`)

Row-driven box health, P63 disk stewardship, and read-only cleanup screening (`T37`, `G09`).

Thresholds live once in `installer/rows/disk-caps.csv` and `installer/rows/box-disk-profiles.csv`. Health checks and catalogued remediations sit right beside them:

- `installer/rows/box-doctor-checks.csv` — ordered checks (`BD01`–`BD10`): disk floor/alarm, workspace clone totals, per-clone cap, clone retention age, `link-outbox` / `publish-outbox` / `team-out` stall ages, `.derpy/repo-mirror.git` lag, zero-byte DriveFS upload stalls (`G13`), and platform capability checks (`G09`).
- `installer/rows/box-doctor-remediation.csv` — catalogued responses (`wake_model=no`) vs `UNCATALOGUED_FAILURE` (`wake_model=yes`). **A model wakes only on an uncatalogued failure.** Removal of dirty, unique-commit, or unclear leftovers always stays the owner's call (`owner_approval_needed=yes`).

## Commands

```bash
python installer/box_doctor.py check
python installer/box_doctor.py diagnose --work . --box derpy
python installer/box_doctor.py diagnose --work . --box beast --format json
python installer/box_doctor.py diagnose --work . --box derpy --format csv
python -W error::SyntaxWarning -m unittest installer/test_box_doctor.py -v
```
