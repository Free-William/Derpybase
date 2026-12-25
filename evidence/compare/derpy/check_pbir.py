"""K12 static negative control, without running Power BI."""
if not __debug__:
    raise SystemExit("Run without Python optimization")

import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "kernel"))
import bi_roundtrip as bi

ir = bi.new_ir("Trial", tables=[dict(name="Sales", columns=[dict(name="Region")],
                                     measures=[dict(name="Revenue"), dict(name="Cost")])])
chart = dict(type="bar", values=["Revenue", "Cost"])
files = bi.pbir_files(ir, "Report", "Model", {"pages": [{"name": "Trial", "visuals": [chart]}]})
visual = next(v for name, v in files.items() if name.endswith("/visual.json"))
state = visual["visual"]["query"]["queryState"]
state["Series"] = {"projections": [bi._proj(ir, "Region", True)]}
required = {("Series", "Sales.Region"), ("Y", "Sales.Revenue"), ("Y", "Sales.Cost")}
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "visual.json"
    for case in ("intact", "damaged"):
        if case == "damaged":
            del state["Series"]
            state["Y"]["projections"].pop()
        path.write_text(json.dumps(visual))
        roles = json.loads(path.read_text())["visual"]["query"]["queryState"]
        found = {(role, p["queryRef"]) for role, data in roles.items() for p in data["projections"]}
        missing = required - found
        print(case, sorted(missing))
        assert missing == (set() if case == "intact" else {("Series", "Sales.Region"), ("Y", "Sales.Cost")})
