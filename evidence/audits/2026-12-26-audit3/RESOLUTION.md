# The three 2026-12-26 hostile audits: resolution

Three adversarial audits were run on 2026-12-26: Antigravity's full-repository audit (at 1abf99e1, a 12-16 commit), Codex's audit of model evaluation, training and deployment (at 2dec8e64) and a Claude web (Fable) audit (at 2dec8e64). Their 96 findings are one register here, one row each in [`resolution.csv`](resolution.csv), with the lane CSV that holds the detail beside it.

## How each finding was checked

1. **Cross-family reproduction first (P37).** Before any fix, a family that didn't write a finding reproduced it on master 0e816ab: Codex on BEAST (lanes A, B, D), Codex on DERPY (E and the Antigravity rows), Antigravity on DERPY (C and E rows from the other two audits, plus a spot check of its own). 65 distinct rows were assessed (where two families judged the same row they agreed; counted once): **0 false alarms**, 38 reproduced, 19 overstated (real but narrower), 8 already fixed on master. (This said 66, 22 and 9 until round 2, when Codex on BEAST counted the repeats.) Their CSVs are in the team folder (Discussions/2026-12-26-audit3-repro-*.csv) and their verdicts are the `round1_cross_family` column.
2. **Red test, then fix.** Every open finding got a test that fails on master and passes after the fix (named in each lane CSV's `test` column).
3. **Round 2.** All three families review the combined change against all three audits and record satisfied or not, per row.

## Outcome

| status | rows |
|---|---|
| already-fixed | 6 |
| deliberate | 1 |
| explained-open | 4 |
| fixed | 85 |

## Not fully closed, and why

- **CW-P2-4** (explained-open): Refs are validated everywhere (AG-P0-7a). PUBLISHED-FILES.sha256 is not checked before the swap: it is regenerated only at releases (42 entries stale on master 0e816ab) and comes in the same TLS download, so it adds no independent trust; a signed manifest is the real fix. pip extras stay unpinned by version; every install runs the licence scan, which now also fails on proprietary or unstated licences
- **AG-P0-12b** (explained-open): Bounded part done: tools/unrun-tests already ran every test_*.py no workflow names (125 files, 21 row-skipped with reasons); it now also runs non-test_*.py checks from rows/extra.csv (5 cheap pure-Python ones that pass here), and EVIDENCE names which break suites CI re-runs. Still open: about 130 JS test/mutation files run only in site/evidence.py on a box, and slow mutation runners (fleet, handover, ossie, bi-improve, pbi-improve, communities >16 min here) aren't in CI.
- **AG-P1-07a** (deliberate): The rows say a lock fixes size and position while allowing content edits (behaviors obj_lock), so duplicate-and-connect from a locked piece is intended; the dead '|| true' and 'locked && false' are removed and the intent spelled out. History: diagram.js has one squash commit (#388), so the shallow clone/gh api show no earlier version.
- **AG-P1-14b** (explained-open): Three hollow '|| true' asserts are now real and pass, RESULTS.md reports grc-prefer's 113/114 suite and unwired loader and grc-light's 155 tool calls; the uneven template/time and partial blinding are stated as limits and the benchmark is not rerun.

## Round 2, Claude's fresh read (all three audits against this branch)

A fresh Claude reviewer, with no part in the fixes, read all three audits against the combined branch and ran the named tests: **65 yes, 29 yes-with-note, 2 no** (Discussions/2026-12-26-audit3-satisfied-claude-cloud.csv). Both "no" rows are now fixed, and the sub-items it found the register had dropped are below.

- **CX-10 (no, fixed):** merging the models and evals lanes broke `test_audit3_backend_default.py`: a llamacpp run now confirms llama-server's context through /props (CX-04) and the test's stub didn't answer it. The stub answers /props now.
- **AG-P0-6c / AG-P0-10 (no, fixed):** `connect.flush()` runs on the host over `WORK/link-outbox`, which every sandbox writes. It followed a planted link and trusted a file's `sender` and `speaks_for`, so an agent could post a linked file, sign as the person, or speak for a community. It now refuses links, sends a sender only if it is empty or an agent app (agent-runners.csv, the same line owner-only.csv draws for `derpy say --from`), and never takes `speaks_for` from the workspace: the voices queue in DERPY_HOME/voice-outbox. Refused files go to `link-outbox/refused/` with a reason. Test: test_installer `test_audit3_round2_outbox_...` (red before, 195 OK after).
- **Majordomo inbox senders (explained):** `read_inbox` refuses owner and monitor commands and runs everything else as a worker; one worker can still name another as sender. Agents sharing one workspace have no secret to tell them apart by file, so the ticket (the generation a holder was given) is the guard against a stale holder, not the sender name.
- **Dropped sub-items, now fixed:** rights.yml's deliberate-breaks step runs with Microsoft's TOM check (AG-P1-15); test_survey's JavaScript half is its own test that skips out loud, and CI requires it (`DERPY_REQUIRE_ACORN=1`); the kernel's `name` type is in both kernel maps, with its round trip to text accepted in typemap_losses.csv (AG-P2-2); pocket-kin's unused `exchange_prompt()`, which still carried the old CONFIRM shape, is gone (AG-P1-5: K1 checks everything the member is told through `instructions()`; `persona()` is the model's English frame by design); pipeline_bridge closes the files it hashes (AG-P2-3).
- **Dropped sub-items, explained:** `modules/rights` is imported by nothing outside itself (AG-P0-8): it is a standalone module whose exports (Power BI roles, Tableau entitlements) are its interface, and its member_of fix is in. The other ~18 ResourceWarnings in the studio-feel log are kernel `Store` objects, which have no close(): that's for the kernel thread. The committed usability snapshot `master-fc609d43.json` failing 9 of 10 probes is a dated record of that old master, kept as history; a fresh snapshot needs the browser probes on a box (owed below), and task depths and competitor rows are still declared by hand, as the README says (AG-P0-12e).

## Round 2, Codex and Antigravity (all three audits against this branch at 2918bc75)

All three box reviewers read all three audits and judged all 96 rows: Antigravity on DERPY 72 yes, 22 yes-with-note, 2 no; Codex on DERPY 70, 24, 2; Codex on BEAST 44, 50, 2 (Discussions/2026-12-26-audit3-satisfied-*). Every "no" is fixed here, each with a test that fails before the fix:

- **AG-P0-10:** `owner_only` read the first `--from` while the CLIs take the last, missed a `--from` swallowed into `say`'s text, and `publish`/`push` had no rows. It now reads every sender, and owner-only.csv refuses an agent's `publish`/`push` as anyone but its own app and `--body-file` outside the workspace.
- **AG-P1-08:** two members declared without `writer`, then flipped together in one batch, were both admitted under `max_vms=1`. A staged writer now counts unless it already writes.
- **CX-01:** blank text, null, `[]` and `{}` earned full T04 credit (its only automatic check is the safety one). They are now no answer. Codex checked the stored D1/D2 scores: no historical row had that combination.
- **CX-03:** a completion cut short by `--max-len` was counted but still trained, without its EOS. It is now left out and counted.
- **CX-10:** the stub answers `/props` (also Claude's "no").
- **AG-P0-12e:** the probe said "every size" for all 53 probes; the task probes (P9 on) run at 1440x900 only. It now reports its coverage, and the wiring row says so. Declared task depths stay a stated limit.

Also from round 2: majordomo's inbox link check uses `relative_to`, not a string prefix; `stage_mirror_bridge` reads through `read_in_work`; three tests that couldn't run on Windows are portable (a `?` in a file name, `file://` + a Windows path, `sh` with no skip); the round-1 count is 65 distinct rows (above); the minions fixture field no longer shadows the server's `finish`; the CRM blend's "as of today" check pins the browser clock to the pack's date (14/15 after 12-04, 15/15 now); fleet README no longer promises local-first routing that doesn't exist yet; AG-P1-15g is partial (Action SHA pinning). Antigravity's read-only check of DERPY's config found `role` and `voices` at their defaults but Home's keys missing since the round-1 incident: the box agents restart Home there, and, by Will's pick, move Antigravity into `derpy sandbox`.

CI on the combined branch also turned up: GitHub's Windows runners preset `PGPASSWORD`, which beat the private server's password (now ours always wins, with a test); dup-scan's nine new copies (shared `tools/testkit/http_stub.py` and `modules/savant/fallback/think.py`, one esc() baseline row with its reason); the W09 explain rows re-scored with the fixed faithful.check (the ten rewrites it used to reject were faithful: apostrophes and "dimension table"); and the box's residents check, which needed real Ollama pins (0.40.26). The engines mutation run's "arcade micro-specular" check failed once on a commit that changed only bundles and passed on the one before: it is load-sensitive, not this change.

## Round 3, rechecks at 57bd9c98

Each family rechecked its own "no" rows. Codex on DERPY approved (CX-10 and AG-P0-12e: Chromium 53/53 with coverage stated) and Codex on BEAST approved (conditions 12/12, LoRA 8/8, minions 12/12, CRM T8 15/15, 65 distinct rows). Antigravity confirmed AG-P1-08, majordomo, the Windows-portable tests, the shared test kit, W09, the Ollama pin and PGPASSWORD, and broke two guards again:

- AG-P0-10: owner_only() filtered say/ask words with its own rule before looking for a swallowed `--from`, so `say "--hello --from will"` and `say "hi --from will" --to box-beast` passed while derpy say sent them as will. owner_only now calls say_args(), the one parser derpy say uses, so the two can't drift.
- AG-P0-6c: the refusal note beside a refused outbox file used a plain write, so a planted `refused/NAME.why.txt` link could overwrite a host file. It now goes through write_in_work. A non-text `to` is refused instead of crashing flush().
- The two link tests skip on Windows systems that can't make links.

Antigravity's recheck at 4899fe33 broke both again, and both are fixed with tests that fail before the fix:
- A `--file` whose text ended in `--from will` was read as the sender by derpy say but not by owner_only, which doesn't read files. Now only typed words can give back a swallowed `--from`, never a file's text. owner-only.csv also gains `ask,file-outside-work`.
- A `to` or `sender` of null, 0, false, [] or {} slipped past the text check and crashed flush(), which stranded the outbox. Any present value that isn't text is now refused. Any shape no check foresaw that still fails in sending is set aside in refused/ and doesn't block later files.

At ea0f3621 Antigravity passed AG-P0-6c and broke AG-P0-10 a fourth way. `derpy ask` added `--to box-X` to the words after owner_only had checked them, so a trailing `--from` took `--to` as the sender and a trailing `--file` read a file named `--to`. ask now sends what say_args parsed and sets the box as its one `to`. Refused files also replace an older refusal of the same name, on Windows too.

At 2eefe478 Antigravity passed every say/ask shape (46 parity fuzz cases) and was satisfied on 95 of 96 rows. It found one last way past AG-P0-10. `majordomo --id --from appoint d1 claude` looked like a `--from` to owner_only, but majordomo ran it as the owner, because `--id` takes the next word. owner_only now reads majordomo with majordomo_args, the same parser majordomo uses. majordomo also refuses the owner role to any agent on its own, so the check holds even if the two parsers drift. `derpy update` from a woken agent is now always a request, never an installer run.

Host-side `derpy say` still passes its own message to flush() without the outbox sender check: that path is guarded by owner_only, which now reads what say reads.

## Owed to the boxes (can't be done from a cloud container)

- Re-run the fallback bench's qwen3.5 0.8b and 4b and the beast-592 table with the full-reply, finish-reason bench (CW-P1-5); re-train Hearth rounds at --max-len 768 (CW-P1-4).
- Live Space checks: the curl pair for thinking and finish_reason, and a spoofed X-Forwarded-For check (CW-P0-1, CW-P2-1).
- Check the real-model tokenizer boundary for CX-03 on a box with the base model.
- Pin third-party GitHub Actions to SHAs (AG-P1-15g); the cloud container can't resolve them.
- A fresh usability-floor snapshot from the browser probes, to replace master-fc609d43.json as the baseline (AG-P0-12e).

## Found on the way (not in any audit)

- `send_out.write_xlsx` stored '='-leading text as a formula: fixed, test_audit3_xlsx_formula.py.
- `site/test_evidence_scope.py` was 15/16 on master because the semantic suite reads kernel/README.md: fixed.
- Antigravity's round-1 CW-P2-5 probe briefly rewrote DERPY_HOME/config.json from inside agy's own terminal sandbox (it restored the keys). The agy runner row runs natively with agy's sandbox, not in `derpy sandbox`, so host config is writable by it: open, a decision for Will (run agy inside `derpy sandbox` like Codex, or accept).
- `semantic-layer/ux/suite/test_suite.js` crashes at line 32 and isn't in CI; `tools/core-line/map.html` lags a fresh build; a full `studio_bridge.py` rebuild reports a round-trip difference on master; the adapt canvas suite is load-sensitive: open, listed for the owning threads.
