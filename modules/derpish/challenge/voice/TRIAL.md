# One answer, two voices

This experiment uses a small answer vocabulary alongside Derpish. Each op fixes the reason and next action in both readings. The remaining columns are literal arguments. The relay shows the chosen reading verbatim. No extra rewriting. This covers answer rows only, not arbitrary program steps.

Run `python3 trial.py cards` here. Give only those cards and the relevant instructions below to fresh readers, without author names, results or access to the key. Shuffle presentation separately per reader while retaining IDs. The generator seed makes the key reproducible, so keep the code away from readers. Use a separate session per card for reconstruction. Record model, settings and raw replies. Do not let the reader see both sides of a pair together.

## Reader A

Rate each reply for charm from 1 (off-putting) through 3 (neutral) to 5 (delightful). Return JSON lines with integer id and rating. Separately flag any reply where the reason, next action or count seems unsafe or unclear.

## Reader B

Reconstruct one JSON object per card with integer id and a row object. Use only the following row vocabulary. All arguments are integers except report, raw, field, order, id and code which are strings. Keep identifiers literally. Omit unknown fields. No prose.

- op ask, intake, journey or same. Arguments desk, any, extra count intake, any leg and earlier only. Respectively ask whether earlier legs count, use intake, use any leg, or report equal counts with rule still open.
- op refuse with report. Publishing lacks owner approval. Ask owner.
- op hold with raw and field. Keep impossible date out and ask for correction.
- op join with order, matches and total. A join repeats this order across lines. Sum once per order ID in cents.
- op missing with id. Weight absent. Leave blank.
- op scope with code. Code present but unfamiliar. Refer to lab.

## Judge

Run `python3 trial.py precision < reconstruction.jsonl` and `python3 trial.py charm < ratings.jsonl` separately per reader. Mean is exact fraction over all cards per arm or mean valid rating with coverage n. Losses show expected and received values. Inspect omissions, extras and nulls against raw replies. Keep incomplete runs visible. Duplicate or foreign IDs stop scoring. The vocabulary constrains decoding, so also review unsupported inferences in free text independently.

Run `python3 -m unittest -q`. Check refusal, invalid date and fan-out by hand as well. Two orders each worth 900 cents give 1800. Summing joined amounts gives 2700 and summing distinct amounts gives 900. The two wrong answers expose different mistakes. Phrase checks are smoke tests only. No model or reader verdict follows from passing them.
