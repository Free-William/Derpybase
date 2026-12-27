"""Read a committed main.shows batch. This report does not reserve seats."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path

import compile as compiler
import derpish
from ticketing import SCOPE


def balances(source):
    """Return (show_id, free, reason) rows for integer counts in unique pos order."""
    language = derpish.Language(packs=["ticketing"])
    name = "show balance"
    key = name, SCOPE
    language.programs[key] = dict(program=name, scope=SCOPE, takes="row", gives="answer",
                                  says="the balance of {1}", about="Show balances", source="B35")
    with Path(__file__).with_name("packs").joinpath("ticketing/snapshot.csv").open(encoding="utf8") as stream:
        language.steps[key] = list(csv.DictReader(stream))
    # A backup on a connection with pending writes can block indefinitely.
    if source.in_transaction:
        raise ValueError("Use a connection outside a transaction")
    with closing(sqlite3.connect(":memory:")) as db:
        source.backup(db)
        ids = db.execute("SELECT show_id FROM main.shows ORDER BY pos").fetchall()
        results = compiler.run_sql_table(db, "shows", language, *key, order_col="pos", schema="main")
        return [(show, free, reason) for (show,), (free, reason) in zip(ids, results, strict=True)]
