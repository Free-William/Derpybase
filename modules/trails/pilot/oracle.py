"""Useful-surprise pilot: ask a tiny world one question.

  python oracle.py --session S --world WA --predict yes --why "..." '{"weight_kg": 5, "zone": 3, "express": 1}'

A prediction (yes/no/pass) is required before the answer is shown, and each session
gets six probes per world. Every probe is appended to logs/<session>.jsonl. The world
files hold hashed answers only; don't open them, iterate them or compute keys yourself:
that is the one move that voids a run (the checker can't see it, so it's on your honour).
"""
import argparse, datetime as dt, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAX_PROBES = 6


def ask(world, inp):
    w = json.load(open(os.path.join(HERE, "worlds", world + ".json")))
    k = hashlib.sha256((w["salt"] + "|" + json.dumps(inp, sort_keys=True)).encode()).hexdigest()[:20]
    return w["table"].get(k, "outside this world's range")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--session", required=True); p.add_argument("--world", required=True, choices=["WA", "WB", "WC"])
    p.add_argument("--predict", required=True, choices=["yes", "no", "pass"]); p.add_argument("--why", default="")
    p.add_argument("input", help="JSON object with the world's inputs")
    a = p.parse_args(argv)
    os.makedirs(os.path.join(HERE, "logs"), exist_ok=True)
    log = os.path.join(HERE, "logs", a.session + ".jsonl")
    done = [json.loads(l) for l in open(log)] if os.path.exists(log) else []
    if sum(1 for r in done if r["world"] == a.world) >= MAX_PROBES:
        sys.exit(f"six probes used in {a.world} for session {a.session}")
    inp = json.loads(a.input)
    got = ask(a.world, inp)
    row = {"at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "session": a.session,
           "world": a.world, "input": inp, "predict": a.predict, "why": a.why, "got": got}
    with open(log, "a") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")
    print(json.dumps({"predicted": a.predict, "answer": got,
                      "probes_left": MAX_PROBES - 1 - sum(1 for r in done if r["world"] == a.world)}))


if __name__ == "__main__":
    main()
