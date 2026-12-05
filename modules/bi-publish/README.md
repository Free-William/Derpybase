# T6 · Publish to Tableau Server or Cloud (draft)

**A blend module.** It takes what T1, T1b or T1c wrote (`.tds`, `.tdsx`, `.twb`, `.twbx`) and publishes it through Tableau's REST API, so the hand-off's last manual step (open in Desktop, Server > Publish) becomes one command.

**Status:** DRAFT, proposed. Written by a Claude session on 2026-12-03 in a Claude Code cloud container. **Not yet run against a real Tableau site.** The tests run it against a local stand-in that answers the way Tableau's REST API reference describes (Publishing Methods, read 2026-12-03): sign-in with a personal access token, project lookup, single-request `multipart/mixed` publish, sign-out.

```
export TABLEAU_PAT_NAME=... TABLEAU_PAT_SECRET=...          # never in a file or on the command line
python publish_tableau.py --server https://tableau.example --site SITE --project "Finance/Claims" \
    "OUT/warehouse - open me in Tableau.twb" OUT/*.tds --overwrite [--dry-run] [--embed-user USER] [--project-id ID]
```

| Step | Check (known-bad input in `test_publish_tableau.py`) |
|---|---|
| 1. Plan | Prints what goes where before anything is sent (`--dry-run` stops here). Only file types Tableau publishes; over 64 MB is refused (upload sessions aren't built yet). Data sources go before workbooks, so a workbook that reads a published source finds it; a workbook that connects to the database itself is named in the plan, since publishing sources beside it doesn't make it use them. Only `https://` servers, unless `--allow-insecure` for a local test server |
| 2. Sign in | Steps down to the server's own REST API version when it's older (`serverinfo`, which answers without a sign-in), so an on-premises Server a few releases back isn't refused. A personal access token from the environment only. A wrong token is named in Tableau's own words |
| 3. Publish | Each data source publishes under its own caption (never Desktop's internal `federated.…` id; a `.tdsx` is read inside), the name Server matches on for an overwrite (with the project), so workbooks built on it keep working as long as field names stay the same. No description is sent, so an overwrite keeps the one a steward wrote on Server. Without `--overwrite` a second publish is refused, as Tableau does. The project must match exactly one: by name, by path from the top (`Finance/Claims`) when names repeat, or by `--project-id`; every project is listed and matched here, so a comma in a name is fine |
| 4. Check | Each answer must carry the published item's id and the project asked for |
| 5. Sign out | Always, even after a failure. When a later file fails, the receipt still lists what published before it |

**Database credentials** are embedded only with `--embed-user` (password from `DERPY_DB_PASSWORD`), and only in data sources. By default each viewer signs in to the database, and the database's own grants decide what they see: hiding a field isn't access control (doc 12 section 9). An overwrite without `--embed-user` replaces the published source's connection, so credentials embedded on Server by hand are replaced too.

**Tableau Cloud** reaches a database on a private network only through Tableau Bridge; a `localhost` URL in the files won't connect from Cloud.

**Still owed for "done with Tableau"** (doc 19 section 7, line 2): a run against a real Tableau Cloud or Server site, audiences mapped to Tableau permissions and row-level controls, and a second person on that site seeing the right fields. Upload sessions for files over 64 MB, nested projects by path, and Tableau Catalog descriptions through the Metadata API come after.

```
python -m unittest test_publish_tableau -v    # 18 tests against the local stand-in
python mutate.py                              # 21 deliberate breaks, each must fail the suite
```
