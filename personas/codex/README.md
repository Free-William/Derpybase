# Codex blind cast and portable Selves

The campaign tag `cast-codex` groups rehearsal characters across three worlds. Active campaign IDs and resident turns keep their existing records. ChatGPT's December 11 DH01 shared cast supplies the seven Daggerheart travelers, with Claude credited for class proposals, Gemini for the folded-note exercise, and the residents for their respective openings. Nell, Bea and Orris have rehearsal copies under new IDs so the active DH01 records retain their references. The 24XX and Bureau casts are this branch's proposals. Archipelago is reserved.

## Character rules

- **Daggerheart.** The signatures are the first listed Experiences. Seven unique highest native traits are impossible with six traits, so the signature distinguishes a bounded application of an Experience. The other +2 Experience serves a different situation. Nell's signature takes the waiting proposal from `dh01_changes.csv`. Bea's signature covers an expected, absent signal in quiet conditions. Orris's applies to an audible chime with its source still in question, and roots can cut it off. Page references are creation pp. 4–6, classes pp. 10–31, equipment pp. 56–57 and 72. This product includes public game content from Daggerheart © Critical Role, LLC under the Darrington Press Community Gaming License. [Daggerheart SRD 2.0](https://www.daggerheart.com/wp-content/uploads/2026/08/DH_SRD_2_2026_08_25.pdf) · [Darrington Press license](https://darringtonpress.com/license/)
- **24XX.** The Exchange uses the SRD's compact three-increase option with one human origin, a local job specialty, one specialty prop, ordinary shift gear and one starting credit. Two increases buy the signature d10 and one buys a supporting d8. Use a default d6 when position permits a risky attempt without relevant training. 24XX rules are CC BY Jason Tocci. [24XX SRD and CC BY 4.0 license](https://jasontocci.itch.io/24xx)
- **GUMSHOE.** The Bureau chooses six investigative build points per investigator at a seven-seat table, split 3/2/1, and a setting ability list consisting of the skills on these sheets. The 60-point general array includes seven distinct signature abilities at 12 and at least one other ability at 8. Health includes its free point. Digital Forensics here is an action to stabilize a fragile digital exhibit under pressure. Document Analysis gets an appropriate core clue without a general roll. First Aid is the Bureau name for the general medical ability. This work is based on the GUMSHOE SRD, a product of Pelgrane Press developed, written and edited by Robin D. Laws, with additional material by Kenneth Hite and Kevin Kulp, under CC BY 3.0. [GUMSHOE SRD pp. 2–4](https://pelgranepress.com/gumshoe/files/GUMSHOE%20SRD%20CC%20version.pdf)

## Run the three storage tiers

From the repository root, use Python 3 with SQLite support.

```sh
python3 personas/codex/self_store.py build /work/.sandbox/personas-codex-databases
python3 personas/codex/self_store.py packet /work/.sandbox/personas-codex-databases/hearth-S1.sqlite --scope work --exercise 0
python3 personas/codex/self_store.py packet /work/.sandbox/personas-codex-databases/mend-S3.sqlite --scope scene --world memory-exchange --exercise 1
```

The builder writes 21 databases and a size, row-count and SHA-256 manifest. Each database holds its own charter, craft and tool references, shared Self rows, its three characters and their sheets, and a tagged exercise bank. Tool references are paths to consult during an authorized workflow. Each holding records its source path and the input file digest. Where the repo lacks community holdings for a home, the Codex craft row gives a proposed first move and limit.

S1 is a compact offline rehearsal bank. S2 and S3 increase the number of generated deck records for retrieval and replay load. They repeat a small set of authored scenarios across evidence, availability and docket variations. Treat these rows as synthetic fixtures. They offer no evidence of lived memory, deeper expertise, or better player performance. S4 is omitted. The shared SELF-TIERS contract was unavailable when this prototype was cut.

Storage size and context size are independent. Send one bounded packet per task or per turn into an isolated context. Within a scene the caller supplies shared facts and player-specific reveals. Each home returns its own move or pass. The caller handles authorization and adjudication. An optional practice prompt omits the control and expected answer. Actual campaign decisions belong in the normal tabletop records.

For a blind comparison, give the same disputed record, confusing interface, and absent owner to all seven work packets. Score the resulting artifacts against `craft.csv`. Repeat with a common scene and the seven selected sheets. Compare S1 against S3 packets at the same exercise ID before attributing any difference to storage size. Name the first action each home took and its stopping condition before revealing the cast.

## Local verification

The tabletop suite passed 11 checks. The cast check covered 21 sheets, including unique signatures within each world, Daggerheart trait distributions and card counts, 24XX increases, and GUMSHOE point totals. SQLite integrity and manifest digests passed for 21 stores. Across 84 reads, the same 28 work or scene payloads matched across tiers after omitting the tier label. The largest normalized JSON packet was 8,175 bytes. Measured file ranges were 118,784–126,976 bytes for S1, 1,007,616–1,032,192 for S2, and 10,002,432–10,022,912 for S3.
