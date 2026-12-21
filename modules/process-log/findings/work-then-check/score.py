"""Score one attempt at a work-then-check task.

  python score.py runs/A4.py 4            hidden tests: passed/total and the failing requirements
  python score.py runs/A4.py 4 --fuzz 3000 --seed 2
                                           task 4 only: share of random inputs where it matches ref/t4.py

Stdlib only. The hidden tests have one test per requirement (test_R1 ...), so a score says which rules a variant
missed, not only how many.
"""
import argparse, importlib.util, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOKENS = ["the", "The", "i", "i'm", "e.g.", "Mr.", "etc.", "word", "pi", "that's", "a", "x", "3:30", "1,000", " ", "  ",
          "\t", ",", ".", "...", "....", "..", "!", "?", ";", ":", "--", "---", "-", '"', "(", "[", "`", "``", "```",
          "\n", "\n\n", "\n\n\n", "hello", "go", "Go", "x,y", "a--b"]


def load(path):
    spec = importlib.util.spec_from_file_location("m%d" % abs(hash(path)), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def hidden(path, task):
    test = os.path.join(HERE, "tests", "hidden_task%d.py" % task)
    out = subprocess.run([sys.executable, test, path], capture_output=True, text=True).stderr
    ran = [l for l in out.splitlines() if l.startswith("Ran ")]
    if not ran:
        return "0/? (did not load)"
    total = int(ran[0].split()[1])
    failed = sorted({l.split()[1] for l in out.splitlines() if l.startswith(("FAIL:", "ERROR:"))})
    return "%d/%d%s" % (total - len(failed), total, ("  missed: " + " ".join(f.replace("test_", "") for f in failed))
                        if failed else "")


def fuzz(path, n, seed, ref="t4.py"):
    rnd = random.Random(seed)
    cases = ["".join(rnd.choice(TOKENS) + rnd.choice(["", " "]) for _ in range(rnd.randint(3, 25))) for _ in range(n)]
    want, got = load(os.path.join(HERE, "ref", ref)).tidy, load(path).tidy
    ok = 0
    for c in cases:
        try:
            ok += got(c) == want(c)
        except Exception:
            pass
    return "%d/%d" % (ok, n)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file")
    ap.add_argument("task", type=int)
    ap.add_argument("--fuzz", type=int, default=0)
    ap.add_argument("--seed", type=int, default=2)
    a = ap.parse_args()
    print("hidden", hidden(os.path.abspath(a.file), a.task))
    if a.fuzz:
        print("fuzz  ", fuzz(os.path.abspath(a.file), a.fuzz, a.seed))
