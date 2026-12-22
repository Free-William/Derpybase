# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""The deterministic route: English cue words to an order, no model. Cue rows live in rows/cues.csv.

Each sentence is cut at its cue words (then, after, before, once, first, at the same time, commas). Each piece holds
the events whose pattern it mentions. Cues give ordered pairs; a later sentence wins over an earlier one when two
pairs disagree, so a follow-up turn ("wait, tell Will first") overrides the first turn. The pairs become Derpish rows
(one do(...) per event, one then(a, b) per pair) and are scored by order.py like any model's reply."""
import csv, os, re, itertools, json, sys
import order as O

CUES = O.load("cues.csv")
CUE_RE = re.compile(r"\b(%s)\b|,|;" % "|".join(sorted((re.escape(c["cue"]) for c in CUES), key=len, reverse=True)), re.I)
KIND = {c["cue"]: c["kind"] for c in CUES}
STRICT = os.environ.get("CUES_ONLY") == "1"   # only pairs a cue word gives; no text-order guesses (so a miss asks)


def pairs_for(text, events):
    pat = {e["event"]: re.compile(e["pattern"], re.I) for e in events}
    sentences = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]
    pairs = {}   # (a, b) -> priority
    parallel = {}   # (a, b) -> priority
    prev_events = []
    order_seen = []
    said = {}   # event -> the latest piece of text that mentions it (so a correction's words win)

    def put(a, b, prio):
        if a == b:
            return
        if (b, a) in pairs and pairs[(b, a)] > prio:
            return
        if parallel.get((a, b), -1) > prio:
            return
        pairs.pop((b, a), None)
        parallel.pop((a, b), None); parallel.pop((b, a), None)
        pairs[(a, b)] = max(prio, pairs.get((a, b), -1))

    for si, s in enumerate(sentences):
        segs, cues, last, cue = [], [], 0, None
        for m in CUE_RE.finditer(s):
            segs.append((cue, s[last:m.start()])); cue = (m.group(1) or ",").lower(); last = m.end()
        segs.append((cue, s[last:]))
        ev = [sorted([e for e in pat if pat[e].search(t)], key=lambda e: pat[e].search(t).start()) for _, t in segs]
        for (_, t), es in zip(segs, ev):
            starts = [pat[e].search(t).start() for e in es] + [len(t)]
            for e, a, b in zip(es, starts, starts[1:]):
                said[e] = t[a:b].strip(" ,;.") if len(es) > 1 else t.strip()
        negated = any(KIND.get(c) == "never" for c, _ in segs if c)
        kinds = [KIND.get(c, "sep") if c else "start" for c, _ in segs]
        allev = [e for es in ev for e in es]
        base = si * 10
        for es in ev:   # inside one piece, events keep the order they are said in
            for a, b in itertools.combinations(es, 2):
                if a not in order_seen and b not in order_seen and not STRICT:
                    put(a, b, base)
        # default: pieces follow text order within a sentence, and sentences follow each other (lowest priority)
        for i, j in (itertools.combinations(range(len(segs)), 2) if not STRICT else []):
            for a in ev[i]:
                for b in ev[j]:
                    if a not in ev[j] and b not in ev[i]:
                        put(a, b, base)
        for a in (prev_events if not STRICT else []):
            for b in allev:
                if b not in prev_events:
                    put(a, b, base - 5)
        for i, k in enumerate(kinds):
            nxt = [e for es in ev[i + 1:] for e in es]
            prv = [e for es in ev[:i] for e in es]
            here = ev[i]
            starts = not prv
            if k == "seq":                      # then
                for a in prv:
                    for b in here:
                        put(a, b, base + 5)
            elif k == "after":                  # after / once / only after / when
                src, dst = (here, nxt) if starts else (here, prv)
                for a in src:
                    for b in dst:
                        put(a, b, base + 5)
            elif k == "before" and negated:     # "never A before B" = B before A
                for a in here:
                    for b in prv:
                        put(a, b, base + 5)
            elif k == "before":
                if not here:                    # "before that": this sentence goes before the last one
                    for a in nxt or allev:
                        for b in prev_events:
                            put(a, b, base + 6)
                else:
                    src, dst = (nxt, here) if starts else (prv, here)
                    for a in src:
                        for b in dst:
                            put(a, b, base + 5)
            elif k == "first":
                firsts = prv[-1:] if prv else here
                for a in firsts:
                    for b in [e for e in dict.fromkeys(order_seen + allev) if e != a]:
                        put(a, b, base + 7)
            elif k == "until":                  # "don't A until B" = B before A
                for a in here:
                    for b in prv:
                        put(a, b, base + 5)
            elif k in ("together", "while"):
                back = next((es for es in reversed(ev[:i]) if es), [])
                ahead = here or next((es for es in ev[i + 1:] if es), [])
                group = (back + ahead) if (k == "while" or len(back) < 2) else back
                for a, b in itertools.permutations(group, 2):
                    pairs.pop((a, b), None); parallel[(a, b)] = base + 8
            elif k == "not together":
                for a, b in itertools.permutations(allev, 2):
                    parallel.pop((a, b), None)
        if any(k == "together" for k in kinds):
            pass
        prev_events = allev or prev_events
        order_seen += [e for e in dict.fromkeys(allev) if e not in order_seen]
    for a, b in parallel:
        pairs.pop((a, b), None)
    return [e for e in order_seen], pairs, set(parallel), said


def as_rows(events_found, pairs, parallel, said):
    lines = ['%s = do("%s")' % (e, said[e].replace('"', "'")) for e in events_found]
    done = set()
    for (a, b) in sorted(pairs):
        lines.append("p_%s_%s = then(%s, %s)" % (a, b, a, b))
    for a, b in sorted(parallel):
        if (b, a) not in done:
            done.add((a, b))
            lines.append("both_%s_%s = do both and wait(%s, %s)" % (a, b, a, b))
    return "\n".join(lines)


if __name__ == "__main__":
    T, E, C = O.task_rows()
    out = []
    for tid, t in T.items():
        r1 = as_rows(*pairs_for(t["ask"], E[tid]))
        r2 = as_rows(*pairs_for(t["ask"].rstrip(" .") + ". " + t["followup"], E[tid]))
        out.append({"task": tid, "model": "rules (cues.csv)", "reply1": r1, "reply2": r2})
    os.makedirs("runs", exist_ok=True)
    with open("runs/rules%s%s.jsonl" % ("-strict" if STRICT else "", "-" + O.SET if O.SET else ""), "w") as f:
        for o in out:
            f.write(json.dumps(o) + "\n")
