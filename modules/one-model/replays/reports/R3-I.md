# R3-B review

1. Reviewed version selection and append behavior in dlt_bridge.py.
2. Reproduced the findings below with `python3 -B repro.py`. Case names match evidence.txt.

- **Observed · origin · lines 150–153.** Land table t(x), then a real table t__v2(x,y). Restart and add y to t. The bridge appends t’s new row to the unrelated table. The reader returns both “real” and “evolved” in t__v2. A matching schema and suffix cannot establish ownership.
- **Observed · race · lines 191–203.** Pause the first writer after it picks t(x), let another sink land t(y), then resume the first writer. Both declare t in the same file. The reader rejects line 3 for changing SCHEMA.
- **Observed · nested · lines 56–72.** Seed t with a nested string a.b, then land a literal string column a__b. The signature erases the path distinction and reuses t. The reader rejects line 2 for a flattened column collision.
- **Observed · missing · lines 110–113.** Add a RECORD with stream t but no record field to a valid file. Reopen and land another row. The file grows to four lines despite the malformed record. The reader raises KeyError('record').
- **Observed · newline · lines 86–121, 200–201.** Strip the final newline from a valid landing, restart and append a matching row. Two JSON objects join on line 2 and the reader refuses the file.
- **Observed · encoding · lines 90–96, 178–179.** Leave a single truncated UTF-8 byte 0xc3 in t.singer.jsonl. Constructing the destination raises UnicodeDecodeError before any other table can land.
- **Observed · stale · lines 141–148.** Land t, move its file away, then reuse the same sink for t. The replacement file starts with RECORD and lacks SCHEMA.
- **Observed · type · lines 34–38, 69–75.** Change x from decimal to double. Both map to number and stay in one file. **Inferred** this contradicts the stated type-change promise if it covers source types.

**Unverified** real dlt and store integration. Test discovery stopped at missing rowkit (one import error). dlt and the kernel are absent. The reproduction stubs those dependencies and uses the exported bridge, serializer and reader. The seal predicted at least three failures, all three reproduced (seal.txt SHA-256 bd8ed5e60420bffe3e1887fa8e65923692ffe811b1912b12f6332f12a1fa7035).
