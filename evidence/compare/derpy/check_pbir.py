"""K12 static negative control, without running Power BI."""
import copy
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "kernel"))
import bi_roundtrip as bi


def projection_binding(role, proj):
    """Return (role, kind, entity, property) for an active, internally consistent PBIR projection, else None."""
    if not isinstance(proj, dict) or proj.get("active", True) is not True:
        return None
    field = proj.get("field")
    if not isinstance(field, dict) or len(field) != 1:
        return None
    kind, spec = next(iter(field.items()))
    if kind not in ("Column", "Measure") or not isinstance(spec, dict):
        return None
    entity = ((spec.get("Expression") or {}).get("SourceRef") or {}).get("Entity")
    prop = spec.get("Property")
    if not isinstance(entity, str) or not entity or not isinstance(prop, str) or not prop:
        return None
    if proj.get("queryRef") != f"{entity}.{prop}":
        return None
    if proj.get("nativeQueryRef") not in (None, prop):
        return None
    return (role, kind, entity, prop)


def missing_bindings(visual, required):
    """Return required (role, kind, entity, property) tuples absent, mutated, or inactive in a PBIR visual."""
    roles = visual["visual"]["query"]["queryState"]
    found = set()
    for role, data in roles.items():
        for proj in data.get("projections", ()):
            binding = projection_binding(role, proj)
            if binding is not None:
                found.add(binding)
    return set(required) - found


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    ir = bi.new_ir("Trial", tables=[dict(name="Sales", columns=[dict(name="Region")],
                                         measures=[dict(name="Revenue"), dict(name="Cost")])])
    # Power BI bar/column/line visuals disable Legend (Series) when Y holds more than one measure,
    # so test colour (Series + 1 Y) and second measure (2 Y) on separate Power BI-valid visuals.
    charts = [
        dict(type="bar", title="Revenue by Region", series=["Region"], values=["Revenue"]),
        dict(type="bar", title="Revenue and Cost", values=["Revenue", "Cost"]),
    ]
    files = bi.pbir_files(ir, "Report", "Model", {"pages": [{"name": "Trial", "visuals": charts}]})
    visuals = [v for name, v in sorted(files.items()) if name.endswith("/visual.json")]
    by_title = {}
    for v in visuals:
        lit = v["visual"]["visualContainerObjects"]["title"][0]["properties"]["text"]["expr"]["Literal"]["Value"]
        by_title[lit.strip("'")] = v
    base_series = by_title["Revenue by Region"]
    base_multi = by_title["Revenue and Cost"]
    req_series = {
        ("Series", "Column", "Sales", "Region"),
        ("Y", "Measure", "Sales", "Revenue"),
    }
    req_multi = {
        ("Y", "Measure", "Sales", "Revenue"),
        ("Y", "Measure", "Sales", "Cost"),
    }
    cases = [
        ("intact", copy.deepcopy(base_series), copy.deepcopy(base_multi), set()),
        ("damaged", copy.deepcopy(base_series), copy.deepcopy(base_multi),
         {("Series", "Column", "Sales", "Region"), ("Y", "Measure", "Sales", "Cost")}),
        ("mutated_field", copy.deepcopy(base_series), copy.deepcopy(base_multi),
         {("Y", "Measure", "Sales", "Cost")}),
        ("inactive", copy.deepcopy(base_series), copy.deepcopy(base_multi),
         {("Series", "Column", "Sales", "Region"), ("Y", "Measure", "Sales", "Cost")}),
    ]
    del cases[1][1]["visual"]["query"]["queryState"]["Series"]
    cases[1][2]["visual"]["query"]["queryState"]["Y"]["projections"].pop()
    cases[2][2]["visual"]["query"]["queryState"]["Y"]["projections"][1]["field"]["Measure"]["Property"] = "Revenue"
    cases[3][1]["visual"]["query"]["queryState"]["Series"]["projections"][0]["active"] = False
    cases[3][2]["visual"]["query"]["queryState"]["Y"]["projections"][1]["active"] = False
    with tempfile.TemporaryDirectory() as tmp:
        p_series = Path(tmp) / "series_visual.json"
        p_multi = Path(tmp) / "multi_visual.json"
        for name, v_ser, v_mul, expected in cases:
            p_series.write_text(json.dumps(v_ser), encoding="utf-8")
            p_multi.write_text(json.dumps(v_mul), encoding="utf-8")
            missing = (
                missing_bindings(json.loads(p_series.read_text(encoding="utf-8")), req_series)
                | missing_bindings(json.loads(p_multi.read_text(encoding="utf-8")), req_multi)
            )
            print(name, sorted(missing))
            assert missing == expected, (name, missing, expected)


if __name__ == "__main__":
    main()
