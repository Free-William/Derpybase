# The worker finished. Why did the team still see an offer?

At checkpoint 3 the lead lost its turn. A replacement accepted the job, loaded it
and reported checkpoint 4 twice. The lead then tried to report checkpoint 5.
Which number should a teammate trust?

Run this simulated takeover from the repository root with Python 3, using
revision `90bcc467a9` plus [the replay](replay_reader.py). It creates a temporary
database and local folders. It needs no connected computer.

```sh
python3 modules/majordomo/replay_reader.py
```

## Accept a retry without advancing twice

We keep a receipt for a command and give each assignment a generation number.
A worker can lose the reply after a successful save. Repeating that command
should recover the reply. A former lead can also arrive late with a higher
number, so accepting the largest checkpoint would let a worker who no longer
owns the job change it.

See [the receipt lookup and generation check](majordomo.py#L120-L166).
The first output line should read

```text
progress events=1, checkpoint=4, late lead=stale_generation
```

The replay counts progress events in SQLite and checks the saved checkpoint.
It cannot tell whether an external action, such as sending a message, happened
twice. Check that action separately before retrying it.

## Copying the banner too early

We got the timing wrong. To let several readers see the same status, we
[write one banner](../../installer/connect.py#L587-L592) and copy it into
the team folder. But [the check copies files before processing the takeover](../../installer/connect.py#L352-L372).
Two readers can agree because they both have the old file.

The second line should read

```text
home=covering, mirror=offered, extra copy=covering
```

At this point the replacement has already saved checkpoint 4. The pending
offer describes the previous check. For a handoff decision, use the current
duty record. A shared offer alone cannot tell you whether to start work.

The replay compares whole files and tries one extra banner copy after the
update. That closes this local gap. It leaves the installed check unchanged.
The test calls the copy helpers in the observed order and checks that order
against the source. It does not run the full scheduler or measure network
delay. Before shipping a change, check that the shared file also reflects a
return to the lead in the same pass, including after a missed sync.
