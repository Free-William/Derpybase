# SPDX-License-Identifier: Apache-2.0
"""Deliberate breaks of goodhumans.py; the tests must catch every one.  python modules/good-humans/mutate.py"""
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MUTANTS = [
    ("columns unchecked", "if have != want:", "if False:"),
    ("extra fields pass", "if None in r or None in r.values():", "if False:"),
    ("duplicates pass", 'if r.get("id") in seen:', "if False:"),
    ("unknown kind passes", 'if r["kind"] not in KINDS:', "if False:"),
    ("undated source passes", r'if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["checked"] or ""):', "if False:"),
    ("limitless source passes", 'if not (r["limit"] or "").strip():\n            bad.append("source', 'if False:\n            bad.append("source'),
    ("http passes", 'if not (r["url"] or "").startswith("https://"):', "if False:"),
    ("overclaimed anchor passes", 'elif STRENGTH.get(s["kind"], 0) < STRENGTH[r["verification"]]:', "elif False:"),
    ("reference anchor passes", 'if r["verification"] not in STRENGTH:', "if False:"),
    ("long quotes pass", "> MAX_PHRASE_WORDS:", "> 999:"),
    ("phrase limit off by one", "> MAX_PHRASE_WORDS:", ">= MAX_PHRASE_WORDS:"),
    ("no paraphrase passes", 'if not (r["paraphrase"] or "").strip():', "if False:"),
    ("unknown person passes", 'if r["person"] not in people:', "if False:"),
    ("unsourced lens passes", 'if not ids(r["anchors"]):', "if False:"),
    ("unknown anchor passes", "if a not in anchors:", "if False:"),
    ("bad regex passes", "re.compile(r[\"pattern\"])", "pass"),
    ("any status passes", 'if r["status"] not in STATUSES:', "if False:"),
    ("no exception passes", 'if not (r["adult_exception"] or "").strip():', "if False:"),
    ("case unknown exception passes", 'if r["exception"] not in kids:', "if False:"),
    ("guards ignored", 'm = re.search(g["pattern"], text)', "m = None"),
    ("quotes unchecked", "if not EXEMPLAR.search(sentence):", "if True:"),
    ("curly quotes skipped", r'[\"“]([^\"”]+)[\"”]', r'\"([^\"]+)\"'),
    ("tags unchecked", 'if "[%s]" % x not in text:', "if False:"),
    ("kindergarten tag skipped", 'ids(c["must_cover"]) + [c["exception"]]', 'ids(c["must_cover"])'),
    ("card unordered", 'sorted(d["lens"], key=lambda r: int(r["order"]))', 'reversed(d["lens"])'),
    ("overlap counts all", "restates = [r for r in lens if ids(r[\"kindergarten\"])]", "restates = list(lens)"),
    ("overlap misses gaps", '"kids_only": [k for k, v in covered_by.items() if not v],', '"kids_only": [],'),
    ("trial brief kind unchecked", 'if r["kind"] not in BRIEF_KINDS:', "if False:"),
    ("trial model role unchecked", 'if r["role"] not in MODEL_ROLES:', "if False:"),
    ("trial rubric polarity unchecked", 'if r["polarity"] not in POLARITIES:', "if False:"),
    ("trial rubric bounds unchecked", "if lo > hi:", "if False:"),
    ("trial run responder unchecked", 'if r["model_id"] not in responders:', "if False:"),
    ("trial run dup blind unchecked", 'if r["blind_id"] in seen_blinds:', "if False:"),
    ("trial run missing file passes", 'if not r["response_file"] or not os.path.isfile(fpath):', "if False:"),
    ("trial run guard mismatch passes", "if live_gv != gv:", "if False:"),
    ("trial run missing cell passes", "if expected_cells - seen_cells:", "if False:"),
    ("trial judge role unchecked", 'if r["judge_id"] not in judges:', "if False:"),
    ("trial score bounds unchecked", "if not (lo <= val <= hi):", "if False:"),
    ("trial empty rationale passes", 'if not (r["rationale"] or "").strip():', "if False:"),
    ("trial net ignores penalty", "return _j_pos(j) - _j_pen(j)", "return _j_pos(j)"),
]


def main():
    src = open(os.path.join(HERE, "goodhumans.py"), encoding="utf-8").read()
    caught = 0
    for name, old, new in MUTANTS:
        assert src.count(old) >= 1, "mutant no longer applies: " + name
        with tempfile.TemporaryDirectory() as tmp:
            for f in ("test_goodhumans.py", "trial.py", "CARD.md", "OVERLAP.md", "TRIAL.md"):
                shutil.copy(os.path.join(HERE, f), tmp)
            for d in ("rows", "examples"):
                shutil.copytree(os.path.join(HERE, d), os.path.join(tmp, d))
            shutil.copytree(os.path.join(HERE, "trial", "responses"), os.path.join(tmp, "trial", "responses"))
            open(os.path.join(tmp, "goodhumans.py"), "w", encoding="utf-8").write(src.replace(old, new, 1))
            r = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_goodhumans"], cwd=tmp,
                               capture_output=True, text=True)
        ok = r.returncode != 0
        caught += ok
        print("%-32s %s" % (name, "caught" if ok else "MISSED"))
    print("%d/%d caught" % (caught, len(MUTANTS)))
    return 0 if caught == len(MUTANTS) else 1


if __name__ == "__main__":
    sys.exit(main())
