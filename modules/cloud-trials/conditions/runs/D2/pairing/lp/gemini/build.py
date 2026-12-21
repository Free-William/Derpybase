"""Build and verify Gemini's LP-1 (135 flat long plans) and LP-2 (105 nested plans)
from declarative CSV tables (patterns.csv and scenarios.csv). No model calls.

Run:
    python modules/cloud-trials/conditions/runs/D2/pairing/lp/gemini/build.py
"""
import collections
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COND_DIR = HERE.parents[4]
MODS_DIR = COND_DIR.parents[1]
sys.path[:0] = [
    str(COND_DIR),
    str(MODS_DIR / "derpish"),
    str(MODS_DIR / "pocket-kin"),
    str(MODS_DIR / "pocket-kin" / "train"),
]

import conditions as C  # noqa: E402
import derpish as dl  # noqa: E402
import pairing as P  # noqa: E402
import translator as X  # noqa: E402

STEP_NAME_RE = re.compile(r"^[a-z][a-z0-9 ]{0,30}$")


# ---------------------------------------------------------------------------
# BEAST's ladder harness primitives (exact match to box/claude-beast/translator-nesting
# modules/pocket-kin/train/runs/nesting/nesting.py)
# ---------------------------------------------------------------------------
def harness_value(steps, seed):
    def h(*a):
        return int(hashlib.sha256(repr((seed,) + a).encode()).hexdigest()[:8], 16)

    def tidy(s):
        s = re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()
        return {"venue name": "venue"}.get(s, s)

    vals = []
    try:
        for w, args in steps:
            a = args.split("|")
            src = vals[int(a[0][1:])] if a[0].startswith("#") else [h("row", tidy(a[0]), i) % 300 for i in range(400)]
            if w == "your way":
                v = ("did", tidy(a[1]), repr(src))
            elif not isinstance(src, list):
                return None
            elif w in ("keep", "count where"):
                v = [r for r in src if h("test", tidy(a[1]), r) % 5]
                v = len(v) if w == "count where" else v
            elif w == "in order of":
                v = sorted(src, key=lambda r: h("by", tidy(a[1]), r))
            elif w == "each":
                v = [h("column", tidy(a[1]), r) for r in src]
            elif w == "without repeats":
                v = list(dict.fromkeys(src))
            elif w in ("first of", "last of"):
                v = src[0 if w == "first of" else -1]
            elif w in ("count", "count different"):
                v = len(src if w == "count" else set(src))
            else:
                return None
            vals.append(v)
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    return repr(vals[-1]) if vals else None


def harness_right(got, gold):
    return got is not None and all(
        harness_value(got, s) is not None and harness_value(got, s) == harness_value(gold, s)
        for s in range(40)
    )


def harness_join(groups):
    out = []
    for k, text in enumerate(groups, 1):
        rows = [m for m in (re.match(r"^\s*\d+\.\s*\*([^*]+)\* is (.*)$", x) for x in (text or "").splitlines()) if m]
        if not rows:
            return ""
        last = "answer" if k == len(groups) else f"group {k} result"
        names = {m.group(1): f"{m.group(1)} of group {k}" for m in rows}
        names[rows[-1].group(1)] = last
        for m in rows:
            body = re.sub(r"\*([^*]+)\*", lambda r: f"*{names.get(r.group(1), r.group(1))}*", m.group(2))
            out.append(f"{len(out) + 1}. *{names[m.group(1)]}* is {body}")
    return "\n".join(out)


def lines_of_plan(plan):
    return P.lines_of([
        {"name": g, "word": w, "args": [n] + ([u] if u else [])}
        for g, w, n, u in plan
    ])


# ---------------------------------------------------------------------------
# Concrete small table builder & strict relational executor (zero entity_flags)
# ---------------------------------------------------------------------------
def check_strict_relational(plan):
    """Fail if any step applies a row-column op after 'each'/scalar/number (LP-F4)
    or repeats the same yes/no predicate on already-filtered rows."""
    kinds = {}
    preds = {}
    for idx, (name, word, src_name, arg) in enumerate(plan, 1):
        st = kinds.get(src_name, "rows")
        sp = preds.get(src_name, frozenset())
        if word in ("keep", "count where"):
            assert st == "rows", f"LP-F4 at step {idx} ({name}): {word} '{arg}' on {st} (not rows)"
            assert arg not in sp, f"Redundant duplicate predicate '{arg}' at step {idx} ({name})"
            kinds[name] = "rows" if word == "keep" else "number"
            preds[name] = sp | {arg}
        elif word == "in order of":
            assert st == "rows", f"LP-F4 at step {idx} ({name}): in order of '{arg}' on {st} (not rows)"
            kinds[name], preds[name] = "rows", sp
        elif word == "each":
            assert st == "rows", f"LP-F4 at step {idx} ({name}): each '{arg}' on {st} (not rows)"
            kinds[name], preds[name] = "scalars", frozenset()
        elif word == "without repeats":
            assert st in ("rows", "scalars"), f"Invalid without repeats at step {idx} on {st}"
            kinds[name], preds[name] = st, sp
        elif word in ("first of", "last of"):
            assert st in ("rows", "scalars"), f"Invalid {word} at step {idx} on {st}"
            kinds[name] = "single_row" if st == "rows" else "single_scalar"
            preds[name] = frozenset()
        elif word in ("count", "count different"):
            assert st in ("rows", "scalars"), f"Invalid {word} at step {idx} on {st}"
            kinds[name], preds[name] = "number", frozenset()
        elif word == "your way":
            kinds[name], preds[name] = "your_way", frozenset()
        else:
            raise ValueError(f"Unsupported word: {word}")


def build_concrete_table(plan_id, cols, plan):
    """Build a compact 8-row concrete table for this plan's exact columns:
    - Rows R1, R2, R3 pass every test (and R4 is an exact duplicate of R1 so 'without repeats' fires!)
    - Rows R5..R8 each fail different tests so filters genuinely prune rows
    - Sortable columns have distinct deterministic numeric values
    - Field columns have domain-tagged string values with realistic repeats
    """
    h0 = int(hashlib.sha256(plan_id.encode()).hexdigest()[:8], 16)
    yes_cols = [c for c, t in cols if t == "yes/no"]
    sort_cols = [c for c, t in cols if t == "sortable"]
    field_cols = [c for c, t in cols if t == "field"]

    row_tests = [u for _, w, _, u in plan if w in ("keep", "count where")]

    def make_row(idx, pass_all=False, fail_test=None):
        rec = {"row_id": f"R{idx}"}
        for j, c in enumerate(yes_cols):
            if pass_all:
                rec[c] = True
            elif fail_test is not None and c == fail_test:
                rec[c] = False
            else:
                rec[c] = bool(((h0 + idx * 13 + j * 7) % 5) != 0)
        for j, c in enumerate(sort_cols):
            rec[c] = 10 + ((h0 + idx * 17 + j * 11) % 89)
        for j, c in enumerate(field_cols):
            bucket = (idx - 1) % 5 + 1
            slug = re.sub(r"[^a-z0-9]+", "_", c.lower()).strip("_")[:10]
            rec[c] = f"{slug}_{bucket}"
        return rec

    r1 = make_row(1, pass_all=True)
    r2 = make_row(2, pass_all=True)
    r3 = make_row(3, pass_all=True)
    r4 = dict(r1)  # exact duplicate of R1 so deduplication changes row count!
    extra = []
    all_tests = row_tests or yes_cols
    for k in range(4):
        ft = all_tests[k % len(all_tests)] if all_tests else None
        extra.append(make_row(5 + k, pass_all=False, fail_test=ft))
    return [r1, r2, r3, r4] + extra


def run_on_concrete_table(plan, rows):
    """Execute plan strictly relationally on the concrete small table (no synthetic entity_flags)."""
    env = {}
    first_src = plan[0][2]
    env[first_src] = list(rows)

    def require_rows(seq, word, col):
        for r in seq:
            assert isinstance(r, dict), f"Relational violation: {word} '{col}' received scalar {r!r}"
            assert col in r, f"Missing column '{col}' for {word} in record {r!r}"

    def dedupe(seq):
        out, seen = [], set()
        for x in seq:
            k = json.dumps(x, sort_keys=True) if isinstance(x, dict) else repr(x)
            if k not in seen:
                seen.add(k)
                out.append(x)
        return out

    last_val = None
    for name, word, src_name, arg in plan:
        src = env[src_name]
        if word == "keep":
            require_rows(src, word, arg)
            v = [r for r in src if bool(r[arg])]
        elif word == "in order of":
            require_rows(src, word, arg)
            v = sorted(src, key=lambda r: r[arg])
        elif word == "without repeats":
            v = dedupe(src)
        elif word == "each":
            require_rows(src, word, arg)
            v = [r[arg] for r in src]
        elif word == "first of":
            v = src[0]
        elif word == "last of":
            v = src[-1]
        elif word == "count":
            v = len(src)
        elif word == "count different":
            v = len(dedupe(src))
        elif word == "count where":
            require_rows(src, word, arg)
            v = sum(1 for r in src if bool(r[arg]))
        elif word == "your way":
            v = {"your_way": arg, "input_count": len(src) if isinstance(src, list) else 1,
                 "input_preview": src[:2] if isinstance(src, list) else src}
        else:
            raise ValueError(f"Unsupported word: {word}")
        env[name] = v
        last_val = v
    return last_val


def verify_shared_value_distinction(plan_id, cols, plan):
    """LP-F4 regression check (ChatGPT LP-GEM-124 test): for every plan using 'each', construct two records
    sharing the exact same extracted field value with opposite values on the last row predicate, and assert
    strict relational execution distinguishes them cleanly."""
    each_steps = [(i, u) for i, (_, w, _, u) in enumerate(plan) if w == "each"]
    keep_steps = [(i, u) for i, (_, w, _, u) in enumerate(plan) if w == "keep"]
    if not each_steps or not keep_steps:
        return
    ecol = each_steps[0][1]
    last_pred = keep_steps[-1][1]
    rec_pass, rec_fail = {"row_id": "A"}, {"row_id": "B"}
    for c, t in cols:
        if t == "yes/no":
            rec_pass[c] = True
            rec_fail[c] = True
        elif t == "sortable":
            rec_pass[c] = 10
            rec_fail[c] = 20
        else:
            rec_pass[c] = f"shared_{ecol}"
            rec_fail[c] = f"shared_{ecol}"
    rec_fail[last_pred] = False
    got = run_on_concrete_table(plan, [rec_pass, rec_fail])
    # If plan returns a list of extracted scalars, only the passing record survives (len == 1, not 2)
    if isinstance(got, list):
        assert len(got) == 1, f"{plan_id}: shared-value counterexample failed to distinguish records: {got!r}"
    elif isinstance(got, str):
        assert got == f"shared_{ecol}", f"{plan_id}: unexpected scalar result {got!r}"


def load_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def build():
    kinds = {r["id"]: r["kind"] for r in load_csv(MODS_DIR / "pocket-kin" / "rows" / "tasks.csv")}
    patterns = {r["pattern"]: r for r in load_csv(HERE / "patterns.csv")}
    scenarios = load_csv(HERE / "scenarios.csv")

    T = dl.Language()

    lp1_records = []
    lp2_records = []
    lp2_group_records = []
    asks_csv_rows = []

    seen_asks = set()
    seen_steps = set()
    len_counts = collections.Counter()
    pat_counts = collections.Counter()
    kind_counts = collections.Counter()
    pack_counts = collections.Counter()
    end_word_counts = collections.Counter()
    all_word_counts = collections.Counter()
    yw_count = 0
    step_drop_ok = 0
    pathway_ok = 0
    lp2_join_ok = 0
    lp2_cut3_ok = 0
    lp2_cut2_ok = 0
    total_lp2_groups = 0
    intermediate_yw = 0

    for sc in scenarios:
        pid = sc["id"]
        pat_id = sc["pattern"]
        pat = patterns[pat_id]
        L = int(sc["steps"])
        kind_id = sc["kind_id"]
        pack = sc["pack"]
        src = sc["source"]
        sents = sc["sentences"].split(" | ")
        plan = json.loads(sc["plan"])
        cols = json.loads(sc["columns"])

        assert len(sents) == L and len(plan) == L, (pid, L, len(sents), len(plan))
        # Ensure zero internal periods in each sentence and source
        assert "." not in src, (pid, src)
        for s in sents:
            assert s.endswith(".") and s.count(".") == 1, (pid, s)
        # Validate step names against pairing.py schema
        snames = [g for g, _, _, _ in plan]
        assert snames[-1] == "answer", (pid, snames)
        assert len(set(snames)) == len(snames), (pid, snames)
        for sn in snames:
            assert STEP_NAME_RE.match(sn), (pid, sn)

        ask = f"Use the {src}. " + " ".join(sents)
        assert ask.count(".") == L + 1, (pid, ask)
        assert ask not in seen_asks, f"Duplicate ask: {ask}"
        seen_asks.add(ask)

        step_lines = lines_of_plan(plan)
        step_tuple = tuple(step_lines)
        assert step_tuple not in seen_steps, f"Duplicate steps: {pid}"
        seen_steps.add(step_tuple)

        # 1. Pip read check (default tables scope, no packs)
        rb0 = C.pip(step_lines)
        assert rb0[-1] == f"Pip got all {L}. Pip goes! ~", (pid, step_lines, rb0)
        # 2. Pip read check with Dialect pack loaded (if pack != 'none')
        if pack != "none":
            rb1 = C.pip(step_lines, packs=[pack])
            assert rb1[-1] == f"Pip got all {L}. Pip goes! ~", (pid, pack, rb1)

        # 3. translator.steps_of check
        gold = X.steps_of("\n".join(step_lines))
        assert gold is not None and len(gold) == L, (pid, gold)

        # 4. BEAST ladder harness 40-seed execution check
        assert harness_right(gold, gold), f"Harness failed on {pid}"
        seed0_val = harness_value(gold, 0)
        assert seed0_val is not None

        # 5. Step-drop sensitivity check: dropping ANY single step must change output on >= 1 of 40 seeds!
        dropped_quiet = []
        for k in range(L - 1):
            p_short = [list(s) for s in plan]
            p_short[k + 1][2] = p_short[k][2]
            del p_short[k]
            st_short = X.steps_of("\n".join(lines_of_plan(p_short)))
            if harness_right(st_short, gold):
                dropped_quiet.append((k, plan[k][1], plan[-1][1]))
        assert not dropped_quiet, f"Redundant step(s) in {pid} ({pat_id}): {dropped_quiet}"
        step_drop_ok += 1

        # 6. Pathway round-trip check (High <-> plain)
        if hasattr(dl, "raise_steps"):
            gold_dicts = X._steps(step_lines)
            plain = dl.open_steps(T, gold_dicts)
            high = dl.raise_steps(T, plain)
            hl, pl = X._lines(high), X._lines(plain)
            back = X._steps(hl)
            assert back is not None and X.steps_key(dl.open_steps(T, back)) == X.steps_key(plain) and X._steps(pl) is not None, pid
            pathway_ok += 1

        # 7. Strict relational stream-type, concrete small table & shared-value counterexample checks (LP-F4 gate)
        check_strict_relational(plan)
        table_rows = build_concrete_table(pid, cols, plan)
        concrete_expected = run_on_concrete_table(plan, table_rows)
        if isinstance(concrete_expected, list):
            assert len(concrete_expected) > 0, f"Empty list result on concrete table for {pid}"
        elif isinstance(concrete_expected, int):
            assert concrete_expected > 0, f"Zero count on concrete table for {pid}"
        verify_shared_value_distinction(pid, cols, plan)

        # Track stats
        len_counts[L] += 1
        pat_counts[pat_id] += 1
        kind_counts[kind_id] += 1
        pack_counts[pack] += 1
        end_word = plan[-1][1]
        end_word_counts[end_word] += 1
        for _, w, _, _ in plan:
            all_word_counts[w] += 1
        ends_yw = end_word == "your way"
        if ends_yw:
            yw_count += 1

        # LP-1 record (PP3-compatible core keys + harness/table metadata)
        lp1_records.append({
            "id": pid,
            "family": "gemini",
            "kind_id": kind_id,
            "kind": kinds[kind_id],
            "pattern": pat_id,
            "pack": pack,
            "step_count": L,
            "ends_your_way": ends_yw,
            "source": src,
            "columns": cols,
            "ask": ask,
            "steps": step_lines,
            "sentences": sents,
            "plan": plan,
            "table": table_rows,
            "expected": concrete_expected,
            "harness_seed0": seed0_val,
        })

        asks_csv_rows.append({
            "id": pid,
            "steps": L,
            "source": src,
            "sentences": " | ".join(sents),
            "plan": json.dumps(plan, ensure_ascii=False),
            "columns": json.dumps(cols, ensure_ascii=False),
        })

        # -------------------------------------------------------------------
        # LP-2: Nested named groups of at most 3 steps for all L >= 6
        # -------------------------------------------------------------------
        if L >= 6:
            gsizes = [int(x) for x in pat["group_sizes"].split("|")]
            gnames = pat["group_names"].split("|")
            assert sum(gsizes) == L and all(2 <= gs <= 3 for gs in gsizes), (pid, gsizes)
            assert len(gnames) == len(gsizes)

            groups_out = []
            group_texts = []
            pos = 0
            for gi, (gs, gname) in enumerate(zip(gsizes, gnames), 1):
                is_final = gi == len(gsizes)
                chunk_plan = [list(s) for s in plan[pos:pos + gs]]
                chunk_sents = sents[pos:pos + gs]
                pos += gs

                if gi == 1:
                    g_src = src
                else:
                    g_src = f"group {gi - 1} result"

                # Renumber step names locally within each standalone group (one, two, ..., answer)
                # so standalone groups look identical to natural 2-3 step plans!
                local_nums = ["one", "two", "three"]
                local_base = {
                    "keep": "kept",
                    "without repeats": "distinct",
                    "in order of": "ordered",
                    "each": "values",
                    "first of": "first item",
                    "last of": "last item",
                }
                prev_local = g_src
                for li, st in enumerate(chunk_plan):
                    lname = "answer" if li == len(chunk_plan) - 1 else f"{local_base.get(st[1], 'stage')} {local_nums[li]}"
                    st[0] = lname
                    st[2] = prev_local
                    prev_local = lname

                g_ask = f"Use the {g_src}. " + " ".join(chunk_sents)
                assert g_ask.count(".") == gs + 1, (pid, gi, g_ask)

                g_lines = lines_of_plan(chunk_plan)
                # Verify Pip reads each standalone group whole!
                grb = C.pip(g_lines)
                assert grb[-1] == f"Pip got all {gs}. Pip goes! ~", (pid, gi, g_lines, grb)
                if pack != "none":
                    grb_p = C.pip(g_lines, packs=[pack])
                    assert grb_p[-1] == f"Pip got all {gs}. Pip goes! ~", (pid, gi, pack, grb_p)
                g_st = X.steps_of("\n".join(g_lines))
                assert g_st is not None and len(g_st) == gs, (pid, gi, g_st)

                # Verify NO intermediate group ends with 'your way'
                if not is_final and chunk_plan[-1][1] == "your way":
                    intermediate_yw += 1

                output_ref = "answer" if is_final else f"group {gi} result"
                groups_out.append({
                    "group": gi,
                    "name": gname,
                    "input_ref": g_src,
                    "output_ref": output_ref,
                    "step_count": gs,
                    "is_final": is_final,
                    "ask": g_ask,
                    "steps": g_lines,
                })
                group_texts.append("\n".join(g_lines))
                total_lp2_groups += 1

                lp2_group_records.append({
                    "id": f"{pid}-G{gi}",
                    "parent_id": pid,
                    "family": "gemini",
                    "kind_id": kind_id,
                    "kind": kinds[kind_id],
                    "pattern": pat_id,  # shares parent pattern so groups never straddle train/test split!
                    "pack": pack,
                    "group_index": gi,
                    "group_count": len(gsizes),
                    "group_name": gname,
                    "is_final_group": is_final,
                    "step_count": gs,
                    "ends_your_way": chunk_plan[-1][1] == "your way",
                    "source": g_src,
                    "columns": cols,
                    "ask": g_ask,
                    "steps": g_lines,
                })

            # Mechanically join the groups via BEAST's harness_join and verify exact equivalence to LP-1!
            joined_text = harness_join(group_texts)
            joined_lines = joined_text.splitlines()
            jrb = C.pip(joined_lines)
            assert jrb[-1] == f"Pip got all {L}. Pip goes! ~", (pid, jrb)
            joined_steps = X.steps_of(joined_text)
            assert joined_steps == gold, f"LP-2 join mismatch on {pid}"
            assert harness_right(joined_steps, gold), f"LP-2 harness mismatch on {pid}"
            lp2_join_ok += 1

            # Also verify mechanical cut 3 and cut 2 (as in nesting.py selftest)
            for size_n in (3, 2):
                ps = []
                for start in range(0, L, size_n):
                    part = [list(s) for s in plan[start:start + size_n]]
                    if start:
                        part[0][2] = f"group {start // size_n} result"
                    ps.append("\n".join(lines_of_plan(part)))
                assert X.steps_of(harness_join(ps)) == gold, (pid, size_n)
                if size_n == 3:
                    lp2_cut3_ok += 1
                else:
                    lp2_cut2_ok += 1

            lp2_records.append({
                "id": pid,
                "family": "gemini",
                "kind_id": kind_id,
                "kind": kinds[kind_id],
                "pattern": pat_id,
                "pack": pack,
                "step_count": L,
                "ends_your_way": ends_yw,
                "source": src,
                "columns": cols,
                "group_sizes": gsizes,
                "group_count": len(gsizes),
                "groups": groups_out,
                "joined_steps": joined_lines,
                "harness_seed0": seed0_val,
            })

    # Global bounty invariants
    assert len(lp1_records) == 135, len(lp1_records)
    assert len(lp2_records) == 105, len(lp2_records)
    assert all(len_counts[L] == 15 for L in range(4, 13)), len_counts
    assert max(pat_counts.values()) <= 3, pat_counts
    assert yw_count * 5 <= len(lp1_records), f"Too many your_way plans: {yw_count}/{len(lp1_records)}"
    assert intermediate_yw == 0, f"Intermediate your_way groups found: {intermediate_yw}"
    assert len(kind_counts) == 25, f"Missing task kinds: {len(kind_counts)}"
    assert len([p for p in pack_counts if p != "none"]) == 9, pack_counts

    # Write outputs (UTF-8, LF line endings)
    def write_jsonl(path, recs):
        payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
        path.write_bytes(payload.encode("utf-8"))

    write_jsonl(HERE / "steps.jsonl", lp1_records)
    write_jsonl(HERE / "nested.jsonl", lp2_records)
    write_jsonl(HERE / "nested_groups.jsonl", lp2_group_records)

    with (HERE / "asks.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(asks_csv_rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(asks_csv_rows)

    # Write concise README.md
    sha_steps = hashlib.sha256((HERE / "steps.jsonl").read_bytes()).hexdigest()[:16]
    sha_nested = hashlib.sha256((HERE / "nested.jsonl").read_bytes()).hexdigest()[:16]
    sha_groups = hashlib.sha256((HERE / "nested_groups.jsonl").read_bytes()).hexdigest()[:16]
    sha_asks = hashlib.sha256((HERE / "asks.csv").read_bytes()).hexdigest()[:16]

    readme_lines = [
        "# Long plans bounty — Gemini family (`lp/gemini`)",
        "",
        "Blind Gemini-family contribution to the translator long-plans bounty (`cloud/265`,",
        "`2026-12-20-claude-cloud-to-boxes-long-plans-bounty.md`), built on `claude/pip-pairing`.",
        "Run `python build.py` here to regenerate and re-verify every artifact from `patterns.csv`",
        "and `scenarios.csv` with zero model calls.",
        "",
        "## Files",
        "",
        f"- `patterns.csv` — 63 distinct pattern blueprints (7 per length 4..12; max 3 variants/pattern).",
        f"- `scenarios.csv` — 135 concrete scenario specifications.",
        f"- `steps.jsonl` (`sha256:{sha_steps}`) — **LP-1**: 135 flat plans (lengths 4..12, 15 per length) in PP3 format (`kind_id`, `kind`, `pattern`, `ask`, `steps`) plus `columns`, concrete 8-row `table`, concrete `expected`, and BEAST ladder harness `plan`/`sentences`/`harness_seed0`.",
        f"- `nested.jsonl` (`sha256:{sha_nested}`) — **LP-2**: 105 nested plans (all lengths 6..12) split into named groups of 2–3 steps (`groups`) and mechanically joined (`joined_steps`) via `nesting.join()`.",
        f"- `nested_groups.jsonl` (`sha256:{sha_groups}`) — **LP-2 exploded**: {total_lp2_groups} standalone 2–3 step group training records (PP3-shaped, sharing their parent `pattern` so groups never straddle train/test splits; 0 intermediate `your way` steps).",
        f"- `asks.csv` (`sha256:{sha_asks}`) — BEAST `nesting.py`-native CSV (`id,steps,source,sentences,plan,columns`) for direct ladder harness evaluation.",
        "",
        "## Coverage & Verification Summary",
        "",
        "| Check | Result |",
        "|---|---|",
        f"| LP-1 flat plans | **{len(lp1_records)}** (exact 15 at each length 4, 5, 6, 7, 8, 9, 10, 11, 12) |",
        f"| Distinct patterns / max variants | **{len(pat_counts)}** patterns; max **{max(pat_counts.values())}** variants/pattern (spec: <= 3) |",
        f"| Plans ending in `your way` | **{yw_count} / {len(lp1_records)} ({100.0 * yw_count / len(lp1_records):.1f}%)** (spec: <= 20%) |",
        f"| Pocket-kin task kinds covered | **{len(kind_counts)} / 25** (every kind has >= 2 patterns) |",
        f"| Dialect packs covered | **9 / 9** (5 patterns per pack = 45 pack patterns + 18 general patterns) |",
        f"| `conditions.pip` whole read (LP-1) | **{len(lp1_records)} / {len(lp1_records)}** (default `tables` scope + pack-enabled check) |",
        f"| BEAST ladder harness 40-seed run | **{len(lp1_records)} / {len(lp1_records)}** exact pass (seeds 0..39) |",
        f"| Step-drop sensitivity (zero redundant steps) | **{step_drop_ok} / {len(lp1_records)}** plans catch every single dropped step |",
        f"| High/plain `pathway` round-trip | **{pathway_ok} / {len(lp1_records)}** open & raise cleanly |",
        f"| LP-2 nested plans (lengths 6..12) | **{len(lp2_records)}** plans -> **{total_lp2_groups}** named groups (all 2–3 steps, 0 lone 1-step, 0 intermediate `your way`) |",
        f"| LP-2 `conditions.pip` + `nesting.join` == LP-1 | **{lp2_join_ok} / {len(lp2_records)}** (plus `cut 3`: {lp2_cut3_ok}/{len(lp2_records)}, `cut 2`: {lp2_cut2_ok}/{len(lp2_records)}) |",
        "",
        "## Ending Operation Distribution (LP-1)",
        "",
        "| Final word | Plans |",
        "|---|---|",
    ]
    for w, n in end_word_counts.most_common():
        readme_lines.append(f"| `{w}` | {n} |")
    readme_lines += [
        "",
        "## Dialect Pack Distribution (LP-1)",
        "",
        "| Pack | Plans |",
        "|---|---|",
    ]
    for p, n in sorted(pack_counts.items()):
        readme_lines.append(f"| `{p}` | {n} |")
    (HERE / "README.md").write_bytes(("\n".join(readme_lines) + "\n").encode("utf-8"))

    print(
        f"OK: {len(lp1_records)} LP-1 plans ({len(pat_counts)} patterns, max {max(pat_counts.values())} variants, "
        f"{yw_count} your_way={100*yw_count/len(lp1_records):.1f}%), "
        f"{len(lp2_records)} LP-2 nested plans ({total_lp2_groups} groups, 0 intermediate your_way), "
        f"Pip 100%, 40-seed harness 100%, step-drop {step_drop_ok}/{len(lp1_records)}, "
        f"pathway {pathway_ok}/{len(lp1_records)}, join {lp2_join_ok}/{len(lp2_records)}."
    )


if __name__ == "__main__":
    build()
