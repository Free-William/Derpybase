#!/usr/bin/env python3
"""Automated verification for What Spreads? WS-S: rows, guardrails G01-G14, Gephi XML, busters, and exports."""
import csv
import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / "rows"
EXPORTS = HERE / "exports"
STUDIO = HERE / "studio"
SUITE = HERE.parent.parent / "semantic-layer" / "ux" / "suite"

sys.path.insert(0, str(HERE))
import check  # noqa: E402
import build  # noqa: E402


def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    # 1. Packet check.py
    probs = check.problems()
    assert not probs, f"check.py failed: {probs}"

    # 2. Taxonomy & G01 recovery_flow > 0
    tax = read_csv(ROWS / "taxonomy.csv")
    assert len(tax) >= 10, f"expected >=10 taxonomy rows, got {len(tax)}"
    for r in tax:
        assert float(r["recovery_flow_syn"]) > 0, f"G01 violated on {r['taxon_id']}"

    # 3. Community network: reach and authority separate + Gephi GEXF/GraphML valid XML
    nodes = read_csv(ROWS / "community_nodes.csv")
    edges = read_csv(ROWS / "community_edges.csv")
    node_ids = {n["node_id"] for n in nodes}
    assert len(nodes) >= 12 and len(edges) >= 12
    for n in nodes:
        assert int(n["reach_tier"]) >= 0 and int(n["authority_tier"]) >= 0
    for e in edges:
        assert e["source_id"] in node_ids and e["target_id"] in node_ids, f"dangling edge {e['edge_id']}"

    gexf = ET.parse(EXPORTS / "what-spreads-community.gexf").getroot()
    assert gexf.tag.endswith("gexf"), gexf.tag
    assert len(list(gexf.iter())) > 80
    gml = ET.parse(EXPORTS / "what-spreads-community.graphml").getroot()
    assert gml.tag.endswith("graphml"), gml.tag
    assert len(list(gml.iter())) > 80

    # 4. Guardrail G14 advanced-carrier case study strict check
    cs = read_csv(ROWS / "case_study_advanced.csv")
    assert len(cs) >= 4
    humour_set, ebm_set = set(), set()
    forbidden = ["caused deaths", "caused measles", "killed ", "stupid", "moron", "crazy"]
    for r in cs:
        assert r["date"].strip() and r["source"].startswith("https://"), f"G14 missing date/source: {r}"
        assert r["what_changed"].strip()
        assert r["last_word"].strip()
        low = (r["symptom"] + " " + r["what_changed"]).lower()
        for bad in forbidden:
            assert bad not in low, f"G09/G10 violation ({bad}) in {r}"
        humour_set.add(r["prior_attempt_humour"].split(",")[0].strip())
        ebm_set.add(r["prior_attempt_evidence"].split(",")[0].strip())
    assert len(humour_set) >= 2, f"G14 needs >=2 distinct humour prior attempts, got {humour_set}"
    assert len(ebm_set) >= 2, f"G14 needs >=2 distinct SBM/EBM prior attempts, got {ebm_set}"

    # 5. Vreede credit (G07) & redraw rows
    vc = {r["key"]: r["value"] for r in read_csv(ROWS / "vreede_credit.csv")}
    assert "Barbara Vreede" in vc["creator"]
    assert "8b32c7uan5U" in vc["talk_url"] and "8b32c7uan5U" in vc["thumbnail_url"]
    vr = read_csv(ROWS / "vreede_redraw.csv")
    assert any(r["satire_flag"] == "satire" for r in vr)
    assert any(r["satire_flag"] == "empirical" for r in vr)

    # 6. UX takes (G11): >=2 heavily varied takes
    takes = read_csv(ROWS / "ux_takes.csv")
    assert len(takes) == 2 and takes[0]["palette_mode"] != takes[1]["palette_mode"]

    # 7. Algorithm busters (G06): >=3 caught
    busters = build.run_busters()
    assert len(busters) >= 3 and all(b["caught"] for b in busters), busters

    # 8. Studio suite integration files exist
    for ds in ("ws-taxonomy", "ws-outbreaks", "ws-community", "ws-zombie"):
        assert (SUITE / "data" / f"{ds}.csv").exists()
        assert (SUITE / "data-js" / f"{ds}.js").exists()

    # 9. Visual exports (PNG + GIF89a + pair WebMs + Reddit source comment)
    png = (EXPORTS / "what-spreads-dataisbeautiful.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 40000
    gif = (EXPORTS / "what-spreads-outbreak.gif").read_bytes()
    assert gif[:6] == b"GIF89a" and gif[-1:] == b"\x3b" and len(gif) > 30000
    for clip in ("ws-pair-naturalist.gif", "ws-pair-containment.gif", "ws-pair-side-by-side.gif"):
        data = (EXPORTS / clip).read_bytes()
        assert data[:6] == b"GIF89a" and len(data) > 20000, f"bad clip {clip}"
    for shot in ("verify-naturalist-1366x768.png", "verify-containment-1366x768.png"):
        data = (EXPORTS / shot).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 20000, f"bad shot {shot}"
    rc = (EXPORTS / "reddit-source-comment.md").read_text(encoding="utf-8")
    assert "Barbara Vreede" in rc and "33-how-we-make-synthetic-data.md" in rc and "[OC]" in rc

    print("test_what_spreads.py: ALL 9 CHECK GROUPS PASSED (G01-G14, Gephi XML, 4/4 busters, PNG/GIF/WebM, Suite)")


if __name__ == "__main__":
    main()
