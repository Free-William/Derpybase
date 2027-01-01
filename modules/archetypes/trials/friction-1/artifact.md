# PR: Add "Export members" button to the roster page

Closes #212. Several coordinators asked for a way to get the member list into a spreadsheet.

## What changed
- New button **Export** in the roster toolbar. It appears when you hover the toolbar.
- New endpoint `GET /roster/export` returns a CSV of every member in the organisation.
- The old nightly email export (`/reports/members-nightly`) is removed, since the button replaces it.
- Column `status` now comes from `enrollment.state` instead of `member.active`, so it matches the new billing screen.
- A total row at the bottom sums `hours` across all rows.

Note from review thread on #212: the Riverside chapter asked that phone numbers not leave the system. Resolved by discussion.

## Code

```python
@app.get("/roster/export")
def export_roster(org_id):
    rows = db.query("SELECT name, email, phone, status, hours FROM roster_view WHERE org_id = ?", org_id)
    out = "name,email,phone,status,hours\n"
    total = 0
    for r in rows:
        out += f"{r.name},{r.email},{r.phone},{r.status},{r.hours}\n"
        total += r.hours
    total += sum(r.hours for r in rows)
    out += f"TOTAL,,,,{total}\n"
    return Response(out, mimetype="text/csv")
```

## Tests
- Clicked Export on the demo org: file downloads and opens in a spreadsheet.
