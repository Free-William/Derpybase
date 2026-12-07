# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Checks for Trace, a pack of CSV stacked on Paper Trail: a policy against a form's settings.
  python modules/trace/test_trace.py        (browser checks need node with Playwright)"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "paper-trail"))
from checks import built, check, done, own_holds, pages  # noqa: E402

PACK = os.path.join(HERE, "pack")
out, data, ents = built(os.path.join(HERE, "samples", "policy-form"), PACK)
m = {i[8:]: e for i, e in ents.items() if e.get("kind") == "mapping"}

check(sorted(n for n in os.listdir(HERE) if n.endswith(".py")) == ["prove.py", "test_trace.py"], "Trace is rows, plus one small prover that runs check rows")
check({k: v["fit"] for k, v in m.items()} == {"mileage": "clean", "deadline": "held", "local": "held", "receipt": "held", "review": "held"},
      "one mapping is clean and four are held")
check(m["mileage"]["backed"] == 1 and m["mileage"]["against"] == 0, "the clean one has approved evidence that agrees and none that differs")
check([m[k]["hold_reason"] for k in ("deadline", "local", "receipt", "review")] ==
      ["definition mismatch", "definition mismatch", "statement not in force", "nothing built"], "each held mapping names its reason")
check(own_holds(data, "mapping:") + own_holds(data, "evidence:") == [
    ("mapping:deadline", "fit", "a mapping with approved evidence that differs can't be clean: a hold is never a pass"),
    ("mapping:names-match", "fit", "a new record can't start with fit 'clean'"),
    ("mapping:receipt", "fit", "clean needs approved, quoted evidence on the meaning and a statement that is in force. Matching names never make a mapping clean"),
    ("evidence:invented", "says", "evidence must be quoted word for word from the passage it names")],
      "the four planted bad changes are each held for their own reason: evidence that differs, a mapping born clean, "
      "a statement in dispute, and evidence that isn't in its passage")
check(len(own_holds(data, "statement:")) == 2, "the policy sample's own holds are unchanged underneath")
check(ents["statement:deadline-2026"]["cover"] == "held or open" and ents["statement:mileage-2026"]["cover"] == "clean"
      and ents["statement:local-travel"]["cover"] == "nothing mapped" and ents["statement:mileage-2025"]["cover"] == "not in force",
      "every statement says whether it is covered: clean, held or open, nothing mapped, or not in force")

got = pages([("policy-form", out, [], [("mapping:deadline", "fit", "clean"), ("mapping:local", "fit", "proposed")])])
if got:
    g = got["policy-form"]
    check(not g["errs"] and g["rows"] > 0, "the page runs with no errors")
    check(g["gates"][0].get("code") == "HOLD-TRANSITION" and "hold is never a pass" in g["gates"][0]["why"] and g["gates"][1].get("ok"),
          "the page's gate holds a held mapping called clean, and lets a held mapping go back to proposed")
done()
