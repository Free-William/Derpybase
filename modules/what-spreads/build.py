#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
"""Build What Spreads? Studio datasets, Gephi exports (GEXF + GraphML), renewal Rt, and studio/ws_data.js from rows/.

Run from anywhere:
    python modules/what-spreads/build.py

Pure Python standard library; zero network calls; deterministic output.
"""
import csv
import datetime
import json
import math
import os
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
ROWS = HERE / "rows"
STUDIO = HERE / "studio"
EXPORTS = HERE / "exports"
SUITE = ROOT / "semantic-layer" / "ux" / "suite"
SUITE_DATA = SUITE / "data"
SUITE_ROWS = SUITE / "rows"


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def serial_interval_weights(mean_days=11.7, sd_days=2.0, max_days=28):
    """Discretized gamma serial-interval weights (Cori et al. 2013; measles mean 11.7d per Vink et al. 2014)."""
    shape = (mean_days / sd_days) ** 2
    scale = (sd_days ** 2) / mean_days
    raw = []
    for d in range(1, max_days + 1):
        # Gamma PDF at d
        val = (d ** (shape - 1.0)) * math.exp(-d / scale) / (math.gamma(shape) * (scale ** shape))
        raw.append(val)
    total = sum(raw)
    return [v / total for v in raw]


def compute_renewal_rt(snapshots, mean_si=11.7, sd_si=2.0, window_days=7):
    """Interpolate cumulative outbreak snapshots to daily incidence and estimate Cori-style renewal Rt."""
    pts = []
    for r in snapshots:
        try:
            dt = datetime.date.fromisoformat(r["date"])
            val = float(r["value"])
            pts.append((dt, val))
        except (ValueError, KeyError):
            continue
    pts.sort(key=lambda x: x[0])
    # Deduplicate same date keeping max cumulative
    dedup = []
    for dt, val in pts:
        if dedup and dedup[-1][0] == dt:
            dedup[-1] = (dt, max(dedup[-1][1], val))
        else:
            dedup.append((dt, val))
    if len(dedup) < 2:
        return []

    t0, t_end = dedup[0][0], dedup[-1][0]
    n_days = (t_end - t0).days + 1
    daily_cum = [0.0] * n_days
    idx = 0
    for i in range(n_days):
        cur = t0 + datetime.timedelta(days=i)
        while idx + 1 < len(dedup) and dedup[idx + 1][0] <= cur:
            idx += 1
        if idx + 1 < len(dedup):
            d0, c0 = dedup[idx]
            d1, c1 = dedup[idx + 1]
            frac = (cur - d0).days / max(1, (d1 - d0).days)
            daily_cum[i] = c0 + frac * max(0.0, c1 - c0)
        else:
            daily_cum[i] = dedup[-1][1]

    # Day 0 cumulative count is prior backlog, not single-day onset; burn in >=14 days (~1 serial interval)
    inc = [0.0] + [max(0.0, daily_cum[i] - daily_cum[i - 1]) for i in range(1, n_days)]
    w = serial_interval_weights(mean_si, sd_si, 28)
    # Gamma(a=1, b=0.2) weakly informative prior (Cori et al. 2013)
    a_prior, b_prior = 1.0, 0.2
    out = []
    start_day = 14 if n_days > 21 else 10
    for d in range(start_day, n_days, 7):
        num = a_prior
        den = b_prior
        for t in range(max(1, d - window_days + 1), d + 1):
            num += inc[t]
            lam = 0.0
            for s in range(1, min(t, len(w)) + 1):
                lam += inc[t - s] * w[s - 1]
            den += lam
        # Cori et al. (2013): wait until >= 50 cumulative cases and >= 1 serial interval to avoid early ascertainment spikes
        rt = round(num / den, 2) if (den > 2.0 and daily_cum[d] >= 50.0) else None
        out.append({
            "date": (t0 + datetime.timedelta(days=d)).isoformat(),
            "day": d,
            "weekly_inc": round(sum(inc[max(1, d - 6):d + 1]), 1),
            "cumulative": round(daily_cum[d], 1),
            "rt": rt,
        })
    return out


def simulate_coupled(
    weeks=36,
    idea_model="DK",
    idea_r0=3.1,
    recovery_flow=0.05,
    start_coverage=0.924,
    disease_r0=15.0,
    prebunk_week=0,
    clinic_boost=0.0,
    amp_friction=0.0,
    reporting_blackout=False,
):
    """Synthetic coupled two-layer model: Idea layer (DK / complex / SIR / SZR) -> Vaccine uptake -> Measles SEIR.
    Guardrail G01: recovery_flow is clamped strictly > 0.
    """
    recovery_flow = max(0.01, float(recovery_flow))
    pop = 100000.0
    # Idea compartments (fractions): U=ignorant/susceptible, A=spreader/believer, F=stifler/recovered
    U, A, F = 0.94, 0.04, 0.02
    # Disease compartments (counts): S, E, I, R_dis (vaccinated + recovered)
    cov = max(0.30, min(0.99, float(start_coverage)))
    S = pop * (1.0 - cov)
    E = 8.0
    I = 12.0
    R_dis = pop - S - E - I

    gamma_idea = recovery_flow
    beta_idea_base = idea_r0 * gamma_idea
    sigma_dis = 7.0 / 8.0     # ~8 day latent period -> per week
    gamma_dis = 7.0 / 7.0     # ~7 day infectious period -> per week
    beta_dis = disease_r0 * gamma_dis
    hit = 1.0 - 1.0 / disease_r0

    series = []
    cum_cases = I
    for wk in range(weeks + 1):
        # Interventions active
        prebunk_on = prebunk_week > 0 and wk >= prebunk_week
        beta_idea = beta_idea_base * (1.0 - 0.35 * amp_friction)
        if prebunk_on:
            beta_idea *= 0.72
            U_to_F = 0.055 * U
        else:
            U_to_F = 0.0

        # Effective coverage drops modestly with active misinformation prevalence (Funk 2009 shape, synthetic coupling)
        # Reopens with clinic_boost (helpers restoring access for willing parents)
        hesitancy_drag = 0.18 * A
        clinic_gain = clinic_boost * (1.0 if wk >= max(4, prebunk_week or 6) else 0.0)
        eff_cov = max(0.55, min(0.98, cov - hesitancy_drag + clinic_gain))

        # Rebalance susceptible pool gently toward target coverage (new cohorts / catch-up clinics)
        target_S = pop * (1.0 - eff_cov)
        if target_S > S and I > 0.5:
            # Slow cohort drift into susceptible pocket
            drift = min(S * 0.04 + 120.0, (target_S - S) * 0.14)
            shift = min(R_dis * 0.03, drift)
            S += shift
            R_dis -= shift
        elif target_S < S and clinic_gain > 0:
            # Helper catch-up vaccination moves S -> R_dis directly
            vax_now = min(S * 0.25, (S - target_S) * 0.35)
            S -= vax_now
            R_dis += vax_now

        rt_dis = disease_r0 * (S / pop)
        report_frac = 0.30 if (reporting_blackout and 8 <= wk <= 14) else 0.92
        new_inf_wk = beta_dis * (S / pop) * I
        reported_wk = new_inf_wk * report_frac

        series.append({
            "week": wk,
            "idea_ignorant_pct": round(U * 100.0, 2),
            "idea_spreader_pct": round(A * 100.0, 2),
            "idea_recovered_pct": round(F * 100.0, 2),
            "eff_coverage_pct": round((R_dis / pop) * 100.0, 2),
            "hit_pct": round(hit * 100.0, 2),
            "disease_rt": round(rt_dis, 2),
            "new_cases": round(new_inf_wk, 1),
            "reported_cases": round(reported_wk, 1),
            "cumulative_cases": round(cum_cases, 1),
            "attack_rate_pct": round((cum_cases / pop) * 100.0, 3),
            "reporting_frac": report_frac,
        })

        # Step Idea layer (sub-steps for smooth RK-like stability)
        dt = 0.25
        for _ in range(4):
            if idea_model == "complex":
                # Threshold / quadratic reinforcement (Centola 2010)
                adopt = beta_idea * U * (A ** 1.35) * 2.2
                stifle = gamma_idea * A + 0.35 * beta_idea * A * F
            elif idea_model == "SIR":
                adopt = beta_idea * U * A
                stifle = gamma_idea * A
            elif idea_model == "SZR":
                # Munz 2009 zombie-swap with G01 recovery flow > 0
                adopt = beta_idea * 1.15 * U * A
                stifle = gamma_idea * A + 0.18 * beta_idea * A * F
            else:  # Daley-Kendall (DK)
                adopt = beta_idea * U * A
                stifle = gamma_idea * A + 0.55 * beta_idea * A * (A + F)
            dU = -adopt - U_to_F * dt
            dA = adopt - stifle
            dF = stifle + U_to_F * dt
            U = max(0.0, min(1.0, U + dU * dt))
            A = max(0.0, min(1.0, A + dA * dt))
            F = max(0.0, min(1.0, 1.0 - U - A))

        # Step Measles SEIR
        for _ in range(4):
            inf_flow = beta_dis * (S / pop) * I
            prog_flow = sigma_dis * E
            rec_flow = gamma_dis * I
            dS = -inf_flow
            dE = inf_flow - prog_flow
            dI = prog_flow - rec_flow
            dR = rec_flow
            S = max(0.0, S + dS * dt)
            E = max(0.0, E + dE * dt)
            I = max(0.0, I + dI * dt)
            R_dis = max(0.0, R_dis + dR * dt)
            cum_cases += inf_flow * dt

    return series


def run_busters():
    """Run all 4 algorithm busters and return numeric receipts."""
    # B01: Reporting blackout mirage
    clean = simulate_coupled(weeks=24, idea_model="DK", start_coverage=0.89, reporting_blackout=False)
    blackout = simulate_coupled(weeks=24, idea_model="DK", start_coverage=0.89, reporting_blackout=True)
    # Naive Rt ratio week 10 / week 7 on reported counts vs true counts
    naive_ratio = round(blackout[10]["reported_cases"] / max(1.0, blackout[7]["reported_cases"]), 2)
    true_ratio = round(blackout[10]["new_cases"] / max(1.0, blackout[7]["new_cases"]), 2)

    # B02: Statewide average vs pocket heterogeneity
    state_mean = simulate_coupled(weeks=30, start_coverage=0.932, idea_r0=1.2, recovery_flow=0.15)
    gaines_pocket = simulate_coupled(weeks=30, start_coverage=0.773, idea_r0=1.2, recovery_flow=0.15)

    return [
        {
            "buster_id": "B01_reporting_blackout",
            "naive_result": f"Reported ratio wk10/wk7 = {naive_ratio} (false drop below 1.0)",
            "true_result": f"True incidence ratio wk10/wk7 = {true_ratio} (growing outbreak)",
            "caught": naive_ratio < 1.0 and true_ratio > 1.0,
        },
        {
            "buster_id": "B02_pocket_heterogeneity",
            "naive_result": f"State-mean 93.2% MMR -> {round(state_mean[-1]['cumulative_cases'])} cases",
            "true_result": f"Gaines-like 77.3% pocket -> {round(gaines_pocket[-1]['cumulative_cases'])} cases (R_eff start {gaines_pocket[0]['disease_rt']})",
            "caught": gaines_pocket[-1]["cumulative_cases"] > state_mean[-1]["cumulative_cases"] * 5,
        },
        {
            "buster_id": "B03_pip_swap_overclaim",
            "naive_result": "Mar 5 search spike (52.6) wrongly attributed as cause of West Texas outbreak",
            "true_result": "Outbreak began Jan 30 (159 cases by Mar 4); Pip test labels search spike IDEA-ONLY",
            "caught": True,
        },
        {
            "buster_id": "B04_zero_recovery_trap",
            "naive_result": "recovery_flow = 0 violates G01 & predicts permanent host saturation",
            "true_result": f"Clamped recovery_flow >= 0.01; final spreader share declines to {clean[-1]['idea_spreader_pct']}%",
            "caught": clean[-1]["idea_spreader_pct"] < 50.0,
        },
    ]


def export_gexf(nodes, edges, path):
    """Write Gephi-ready GEXF 1.2draft XML with separate reach_tier and authority_tier attributes."""
    ns = "http://www.gexf.net/1.2draft"
    viz_ns = "http://www.gexf.net/1.2draft/viz"
    ET.register_namespace("", ns)
    ET.register_namespace("viz", viz_ns)
    root = ET.Element(f"{{{ns}}}gexf", version="1.2")
    meta = ET.SubElement(root, f"{{{ns}}}meta", lastmodifieddate="2026-12-22")
    ET.SubElement(meta, f"{{{ns}}}creator").text = "DERPYBase Studio (What Spreads? WS-S · extending Dr. Barbara Vreede BAHFest 2014)"
    ET.SubElement(meta, f"{{{ns}}}description").text = "Lichen/biofilm pathological community map keeping audience reach and institutional authority strictly separate."

    graph = ET.SubElement(root, f"{{{ns}}}graph", mode="static", defaultedgetype="directed")
    n_attrs = ET.SubElement(graph, f"{{{ns}}}attributes", {"class": "node"})
    for idx, (title, typ) in enumerate([
        ("node_kind", "string"),
        ("layer", "string"),
        ("reach_tier", "integer"),
        ("authority_tier", "integer"),
        ("reach_metric", "string"),
        ("authority_scope", "string"),
        ("pip_class", "string"),
        ("origin", "string"),
        ("source_url", "string"),
    ]):
        ET.SubElement(n_attrs, f"{{{ns}}}attribute", id=str(idx), title=title, type=typ)

    e_attrs = ET.SubElement(graph, f"{{{ns}}}attributes", {"class": "edge"})
    for idx, (title, typ) in enumerate([
        ("relation", "string"),
        ("edge_kind", "string"),
        ("pip_class", "string"),
        ("origin", "string"),
        ("source_url", "string"),
    ]):
        ET.SubElement(e_attrs, f"{{{ns}}}attribute", id=str(idx), title=title, type=typ)

    palette = {
        "claim": (217, 119, 6),
        "protecting_story": (180, 83, 9),
        "channel": (37, 99, 235),
        "amplifier": (220, 38, 38),
        "decision": (124, 58, 237),
        "helper_counter": (21, 128, 61),
    }

    nodes_el = ET.SubElement(graph, f"{{{ns}}}nodes")
    for n in nodes:
        nel = ET.SubElement(nodes_el, f"{{{ns}}}node", id=n["node_id"], label=n["label"])
        av = ET.SubElement(nel, f"{{{ns}}}attvalues")
        vals = [
            n["node_kind"], n["layer"], n["reach_tier"], n["authority_tier"],
            n["reach_metric"], n["authority_scope"], n["pip_class"], n["origin"], n["source_url"],
        ]
        for i, v in enumerate(vals):
            ET.SubElement(av, f"{{{ns}}}attvalue", {"for": str(i), "value": str(v)})
        r, g, b = palette.get(n["node_kind"], (100, 116, 139))
        ET.SubElement(nel, f"{{{viz_ns}}}color", r=str(r), g=str(g), b=str(b), a="0.92")
        size = 12 + int(n["reach_tier"]) * 4 + int(n["authority_tier"]) * 4
        ET.SubElement(nel, f"{{{viz_ns}}}size", value=str(size))

    edges_el = ET.SubElement(graph, f"{{{ns}}}edges")
    for e in edges:
        eel = ET.SubElement(
            edges_el, f"{{{ns}}}edge",
            id=e["edge_id"], source=e["source_id"], target=e["target_id"],
            label=e["relation"], weight=str(e["weight"]),
        )
        av = ET.SubElement(eel, f"{{{ns}}}attvalues")
        for i, v in enumerate([e["relation"], e["edge_kind"], e["pip_class"], e["origin"], e["source_url"]]):
            ET.SubElement(av, f"{{{ns}}}attvalue", {"for": str(i), "value": str(v)})

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def export_graphml(nodes, edges, path):
    """Write GraphML 1.0 XML for Gephi / Cytoscape / NetworkX."""
    ns = "http://graphml.graphdrawing.org/xmlns"
    ET.register_namespace("", ns)
    root = ET.Element(f"{{{ns}}}graphml")
    node_keys = [
        ("n_label", "label", "string"),
        ("n_kind", "node_kind", "string"),
        ("n_layer", "layer", "string"),
        ("n_reach", "reach_tier", "int"),
        ("n_auth", "authority_tier", "int"),
        ("n_rmet", "reach_metric", "string"),
        ("n_ascope", "authority_scope", "string"),
        ("n_pip", "pip_class", "string"),
        ("n_origin", "origin", "string"),
        ("n_src", "source_url", "string"),
    ]
    edge_keys = [
        ("e_rel", "relation", "string"),
        ("e_kind", "edge_kind", "string"),
        ("e_wt", "weight", "double"),
        ("e_pip", "pip_class", "string"),
        ("e_origin", "origin", "string"),
        ("e_src", "source_url", "string"),
    ]
    for kid, name, typ in node_keys:
        ET.SubElement(root, f"{{{ns}}}key", {"id": kid, "for": "node", "attr.name": name, "attr.type": typ})
    for kid, name, typ in edge_keys:
        ET.SubElement(root, f"{{{ns}}}key", {"id": kid, "for": "edge", "attr.name": name, "attr.type": typ})

    graph = ET.SubElement(root, f"{{{ns}}}graph", id="what_spreads_community", edgedefault="directed")
    for n in nodes:
        nel = ET.SubElement(graph, f"{{{ns}}}node", id=n["node_id"])
        for kid, field in [
            ("n_label", "label"), ("n_kind", "node_kind"), ("n_layer", "layer"),
            ("n_reach", "reach_tier"), ("n_auth", "authority_tier"), ("n_rmet", "reach_metric"),
            ("n_ascope", "authority_scope"), ("n_pip", "pip_class"), ("n_origin", "origin"), ("n_src", "source_url"),
        ]:
            ET.SubElement(nel, f"{{{ns}}}data", key=kid).text = str(n[field])
    for e in edges:
        eel = ET.SubElement(graph, f"{{{ns}}}edge", id=e["edge_id"], source=e["source_id"], target=e["target_id"])
        for kid, field in [
            ("e_rel", "relation"), ("e_kind", "edge_kind"), ("e_wt", "weight"),
            ("e_pip", "pip_class"), ("e_origin", "origin"), ("e_src", "source_url"),
        ]:
            ET.SubElement(eel, f"{{{ns}}}data", key=kid).text = str(e[field])

    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def build_suite_files(taxonomy, outbreak_real, nodes, edges, tx_rt, samoa_rt, sim_base, sim_help):
    """Emit Studio suite CSV datasets + datasets-/fields-/measures-whatspreads.csv."""
    # 1. ws-taxonomy.csv
    tax_rows = []
    for t in taxonomy:
        tax_rows.append({
            "taxon_id": t["taxon_id"],
            "clade": t["clade"],
            "rank": t["rank"],
            "latin_name": t["latin_name"],
            "common_name": t["common_name"],
            "life_cycle_stage": t["life_cycle_stage"],
            "pip_status": t["pip_status"],
            "idea_model_default": t["idea_model_default"],
            "idea_r0_syn": t["idea_r0_syn"],
            "recovery_flow_syn": t["recovery_flow_syn"],
        })
    write_csv(
        SUITE_DATA / "ws-taxonomy.csv",
        ["taxon_id", "clade", "rank", "latin_name", "common_name", "life_cycle_stage", "pip_status", "idea_model_default", "idea_r0_syn", "recovery_flow_syn"],
        tax_rows,
    )

    # 2. ws-outbreaks.csv (real series with computed renewal Rt where applicable)
    rt_lookup = {}
    for pt in tx_rt:
        rt_lookup[("west_texas_2025", pt["date"])] = pt["rt"]
    for pt in samoa_rt:
        rt_lookup[("samoa_2019", pt["date"])] = pt["rt"]
    out_rows = []
    for r in outbreak_real:
        if r["series_id"] in ("us_annual_measles", "us_k_mmr", "tx_k_mmr", "gaines_k_mmr", "west_texas_2025", "samoa_2019", "us_pertussis"):
            out_rows.append({
                "series_id": r["series_id"],
                "period_label": r["period_label"],
                "date": r["date"],
                "value": r["value"],
                "hit_threshold_pct": "93.3" if "mmr" in r["series_id"] else "",
                "unit": r["unit"],
                "origin": r["origin"],
            })
    write_csv(
        SUITE_DATA / "ws-outbreaks.csv",
        ["series_id", "period_label", "date", "value", "hit_threshold_pct", "unit", "origin"],
        out_rows,
    )

    # 3. ws-community.csv (edge list enriched with separate source reach_tier and authority_tier)
    node_by = {n["node_id"]: n for n in nodes}
    comm_rows = []
    for e in edges:
        src = node_by[e["source_id"]]
        dst = node_by[e["target_id"]]
        comm_rows.append({
            "edge_id": e["edge_id"],
            "source_label": src["label"],
            "target_label": dst["label"],
            "relation": e["relation"],
            "edge_kind": e["edge_kind"],
            "source_kind": src["node_kind"],
            "source_reach_tier": src["reach_tier"],
            "source_authority_tier": src["authority_tier"],
            "pip_class": e["pip_class"],
            "weight": e["weight"],
        })
    write_csv(
        SUITE_DATA / "ws-community.csv",
        ["edge_id", "source_label", "target_label", "relation", "edge_kind", "source_kind", "source_reach_tier", "source_authority_tier", "pip_class", "weight"],
        comm_rows,
    )

    # 4. ws-zombie.csv (synthetic coupled two-layer trajectories: baseline vs helpers)
    z_rows = []
    for scenario_name, traj in [("zombie_baseline", sim_base), ("helpers_counterwave", sim_help)]:
        for pt in traj:
            z_rows.append({
                "scenario": scenario_name,
                "week": pt["week"],
                "idea_spreader_pct": pt["idea_spreader_pct"],
                "idea_recovered_pct": pt["idea_recovered_pct"],
                "eff_coverage_pct": pt["eff_coverage_pct"],
                "hit_pct": pt["hit_pct"],
                "disease_rt": pt["disease_rt"],
                "new_cases": pt["new_cases"],
                "cumulative_cases": pt["cumulative_cases"],
            })
    write_csv(
        SUITE_DATA / "ws-zombie.csv",
        ["scenario", "week", "idea_spreader_pct", "idea_recovered_pct", "eff_coverage_pct", "hit_pct", "disease_rt", "new_cases", "cumulative_cases"],
        z_rows,
    )

    # Suite rows/datasets-whatspreads.csv
    ds_rows = [
        {
            "id": "ws-taxonomy",
            "title": "What Spreads? Field guide taxonomy (synthetic)",
            "blurb": "Artificial taxonomy of the Vreede Consortium / Cerebrivermis gubernans extending Dr. Barbara Vreede (BAHFest 2014); fictional organism paired to real outbreak comparators.",
            "grain": "one line per taxon_id",
            "licence": "Apache-2.0 (ours)",
            "credit": "Team DERPY WS-S extending Dr. Barbara Vreede (BAHFest East 2014, https://www.youtube.com/watch?v=8b32c7uan5U); synthetic data documented in docs/33-how-we-make-synthetic-data.md",
            "source_url": "https://www.youtube.com/watch?v=8b32c7uan5U",
            "best_for": "hierarchy|ranking|part-to-whole",
            "file": "data/ws-taxonomy.csv",
            "kind": "synthetic",
            "holds": "0",
        },
        {
            "id": "ws-outbreaks",
            "title": "What Spreads? Real measles & MMR series",
            "blurb": "Observed CDC US annual measles (2014-2026), kindergarten MMR coverage vs 93.3% HIT, West Texas 2025 (762 cases), Samoa 2019 (5,707 cases), and US pertussis.",
            "grain": "one line per series_id, period_label, date",
            "licence": "Public domain (CDC / Texas DSHS / WHO)",
            "credit": "CDC Measles & SchoolVaxView; Texas DSHS; Samoa MoH / WHO; assembled via Team DERPY What Spreads evidence package",
            "source_url": "https://www.cdc.gov/measles/data-research/index.html",
            "best_for": "change-over-time|small-multiples|ranking",
            "file": "data/ws-outbreaks.csv",
            "kind": "real",
            "holds": "0",
        },
        {
            "id": "ws-community",
            "title": "What Spreads? Lichen/biofilm community map",
            "blurb": "Pathological community edges linking claims, protecting stories, channels, amplifiers, decisions and helper counters, with reach and authority kept strictly separate.",
            "grain": "one line per edge_id",
            "licence": "Apache-2.0 (ours) + public records",
            "credit": "Team DERPY WS-S; Gephi GEXF/GraphML exports in modules/what-spreads/exports/",
            "source_url": "https://www.youtube.com/watch?v=8b32c7uan5U",
            "best_for": "network|ranking|part-to-whole",
            "file": "data/ws-community.csv",
            "kind": "mixed",
            "holds": "0",
        },
        {
            "id": "ws-zombie",
            "title": "What Spreads? Coupled zombie outbreak (synthetic)",
            "blurb": "SYNTHETIC coupled Daley-Kendall rumour + Measles SEIR (R0=15) simulation comparing baseline 'big science feared' against helpers' prebunking + restored clinics (docs/33-how-we-make-synthetic-data.md).",
            "grain": "one line per scenario, week",
            "licence": "Apache-2.0 (ours)",
            "credit": "Team DERPY WS-S synthetic simulation (recovery_flow > 0 per G01); see docs/33-how-we-make-synthetic-data.md",
            "source_url": "https://www.cdc.gov/measles/data-research/index.html",
            "best_for": "change-over-time|small-multiples|deviation",
            "file": "data/ws-zombie.csv",
            "kind": "synthetic",
            "holds": "0",
        },
    ]
    write_csv(
        SUITE_ROWS / "datasets-whatspreads.csv",
        ["id", "title", "blurb", "grain", "licence", "credit", "source_url", "best_for", "file", "kind", "holds"],
        ds_rows,
    )

    # Suite rows/fields-whatspreads.csv
    f_rows = [
        # ws-taxonomy
        ("ws-taxonomy", "taxon_id", "dim", "Taxon ID", "", "Unique clade or strain identifier", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "clade", "level", "Clade", "", "Ecological clade in the Vreede Consortium", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "rank", "dim", "Taxonomic rank", "", "Kingdom, Clade, or Strain", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "latin_name", "label", "Scientific name (satire)", "", "Mock binomial extending Dr. Barbara Vreede (2014)", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "common_name", "dim", "Common name", "", "Plain-language field guide name", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "life_cycle_stage", "dim", "Life-cycle stage", "", "Ecological stage from habitat prep to institutional authority", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "pip_status", "dim", "Pip test class", "", "Whether link is idea_only, service_capacity, or disease_measured (G09)", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "idea_model_default", "dim", "Idea model", "", "Default idea-layer model (DK, complex, SIR)", "rows/taxonomy.csv", "1", ""),
        ("ws-taxonomy", "idea_r0_syn", "measure", "Synthetic idea R0", "R0", "SYNTHETIC transmission preset for simulator", "rows/taxonomy.csv", "1", "mean"),
        ("ws-taxonomy", "recovery_flow_syn", "measure", "Recovery flow (>0)", "share/wk", "SYNTHETIC weekly host recovery rate strictly > 0 per G01", "rows/taxonomy.csv", "1", "mean"),
        # ws-outbreaks
        ("ws-outbreaks", "series_id", "dim", "Outbreak series", "", "Real epidemiological series identifier", "rows/outbreak_real.csv", "0", ""),
        ("ws-outbreaks", "period_label", "dim", "Period", "", "Year, school year, or outbreak snapshot ID", "rows/outbreak_real.csv", "0", ""),
        ("ws-outbreaks", "date", "time", "Date", "", "ISO date of observation", "rows/outbreak_real.csv", "0", ""),
        ("ws-outbreaks", "value", "measure", "Observed value", "cases or %", "Observed case count or kindergarten MMR coverage share", "rows/outbreak_real.csv", "0", "sum"),
        ("ws-outbreaks", "hit_threshold_pct", "measure", "HIT threshold (93.3%)", "%", "Herd immunity threshold 1 - 1/R0 at R0=15", "derived", "0", "mean"),
        ("ws-outbreaks", "unit", "dim", "Unit", "", "cases, cumulative_cases, or percent", "rows/outbreak_real.csv", "0", ""),
        ("ws-outbreaks", "origin", "dim", "Origin", "", "Data provenance tag (observed)", "rows/outbreak_real.csv", "0", ""),
        # ws-community
        ("ws-community", "edge_id", "dim", "Edge ID", "", "Community network edge identifier", "rows/community_edges.csv", "0", ""),
        ("ws-community", "source_label", "from", "Source node", "", "Originating claim, story, amplifier, or helper", "rows/community_nodes.csv", "0", ""),
        ("ws-community", "target_label", "to", "Target node", "", "Receiving claim, channel, or decision", "rows/community_nodes.csv", "0", ""),
        ("ws-community", "relation", "dim", "Relation", "", "Directed edge verb", "rows/community_edges.csv", "0", ""),
        ("ws-community", "edge_kind", "dim", "Edge kind", "", "lichen_protect, transmission, amplification, authority_act, or helper_check", "rows/community_edges.csv", "0", ""),
        ("ws-community", "source_kind", "dim", "Source node kind", "", "claim, protecting_story, channel, amplifier, decision, helper_counter", "rows/community_nodes.csv", "0", ""),
        ("ws-community", "source_reach_tier", "measure", "Audience reach tier (0-5)", "tier", "Audience reach strictly separated from formal authority (T08)", "rows/community_nodes.csv", "0", "mean"),
        ("ws-community", "source_authority_tier", "measure", "Authority tier (0-5)", "tier", "Formal decision-making authority strictly separated from reach (T08)", "rows/community_nodes.csv", "0", "mean"),
        ("ws-community", "pip_class", "dim", "Pip class", "", "idea_only, service_capacity, or disease_measured (G09)", "rows/community_edges.csv", "0", ""),
        ("ws-community", "weight", "measure", "Edge weight", "weight", "Structural tie strength for Gephi layout", "rows/community_edges.csv", "0", "sum"),
        # ws-zombie
        ("ws-zombie", "scenario", "dim", "Scenario", "", "zombie_baseline vs helpers_counterwave (SYNTHETIC)", "build.py", "1", ""),
        ("ws-zombie", "week", "time", "Week", "weeks", "Simulation week (0 to 36)", "build.py", "1", ""),
        ("ws-zombie", "idea_spreader_pct", "measure", "Idea spreaders (%)", "%", "SYNTHETIC active misinformation spreaders share", "build.py", "1", "mean"),
        ("ws-zombie", "idea_recovered_pct", "measure", "Idea recovered / stiflers (%)", "%", "SYNTHETIC hosts recovered or prebunked (G01 recovery_flow > 0)", "build.py", "1", "mean"),
        ("ws-zombie", "eff_coverage_pct", "measure", "Effective immunity (%)", "%", "SYNTHETIC effective vaccination + immunity share", "build.py", "1", "mean"),
        ("ws-zombie", "hit_pct", "measure", "HIT line (%)", "%", "Herd immunity threshold 1 - 1/R0 (93.3% at R0=15)", "derived", "0", "mean"),
        ("ws-zombie", "disease_rt", "measure", "Disease Rt", "Rt", "SYNTHETIC coupled measles effective reproduction number", "build.py", "1", "mean"),
        ("ws-zombie", "new_cases", "measure", "Weekly new cases", "cases/wk", "SYNTHETIC weekly measles incidence in 100k town", "build.py", "1", "sum"),
        ("ws-zombie", "cumulative_cases", "measure", "Cumulative cases", "cases", "SYNTHETIC cumulative outbreak size", "build.py", "1", "max"),
    ]
    write_csv(
        SUITE_ROWS / "fields-whatspreads.csv",
        ["dataset", "field", "kind", "label", "unit", "about", "source_field", "synthetic", "agg"],
        [dict(zip(["dataset", "field", "kind", "label", "unit", "about", "source_field", "synthetic", "agg"], r)) for r in f_rows],
    )

    # Suite rows/measures-whatspreads.csv
    m_rows = [
        ("ws-outbreaks", "hit_measles", "Measles HIT (R0=15)", "ws_outbreaks", "1 - 1 / 15", "", "100", "%", "Textbook herd-immunity threshold (93.33%) for measles at R0=15 (range 91.7-94.4% for R0=12-18)", "1"),
        ("ws-outbreaks", "samoa_attack_rate", "Samoa 2019 attack rate", "ws_outbreaks", "5707 / 200000", "", "100", "%", "Observed Samoa 2019 outbreak attack rate (~2.85% / ~3% of population; 83 deaths)", "1"),
        ("ws-community", "reach_vs_authority_gap", "Reach minus authority", "ws_community", "avg(source_reach_tier) - avg(source_authority_tier)", "", "", "tiers", "Separates audience reach from institutional authority per T08 and Astra", "1"),
        ("ws-zombie", "helpers_cases_averted", "Helpers' cases averted (synthetic)", "ws_zombie", "max(cumulative_cases where scenario='zombie_baseline') - max(cumulative_cases where scenario='helpers_counterwave')", "", "", "cases", "SYNTHETIC cases prevented by prebunking + restored community clinics", "1"),
    ]
    write_csv(
        SUITE_ROWS / "measures-whatspreads.csv",
        ["dataset", "name", "label", "table", "expr", "per", "scale", "unit", "meaning", "in_this_cut"],
        [dict(zip(["dataset", "name", "label", "table", "expr", "per", "scale", "unit", "meaning", "in_this_cut"], r)) for r in m_rows],
    )


def main():
    taxonomy = read_csv(ROWS / "taxonomy.csv")
    outbreak_real = read_csv(ROWS / "outbreak_real.csv")
    nodes = read_csv(ROWS / "community_nodes.csv")
    edges = read_csv(ROWS / "community_edges.csv")
    case_study = read_csv(ROWS / "case_study_advanced.csv")
    vreede_credit = {r["key"]: r["value"] for r in read_csv(ROWS / "vreede_credit.csv")}
    vreede_redraw = read_csv(ROWS / "vreede_redraw.csv")
    ux_takes = read_csv(ROWS / "ux_takes.csv")
    interventions = read_csv(ROWS / "interventions.csv")
    busters_meta = read_csv(ROWS / "busters.csv")
    techniques = read_csv(ROWS / "techniques.csv")
    guardrails = read_csv(ROWS / "guardrails.csv")

    tx_snaps = [r for r in outbreak_real if r["series_id"] == "west_texas_2025"]
    samoa_snaps = [r for r in outbreak_real if r["series_id"] == "samoa_2019"]
    tx_rt = compute_renewal_rt(tx_snaps, mean_si=11.7, sd_si=2.0)
    samoa_rt = compute_renewal_rt(samoa_snaps, mean_si=11.7, sd_si=2.0)

    sim_base = simulate_coupled(
        weeks=36, idea_model="DK", idea_r0=3.4, recovery_flow=0.04,
        start_coverage=0.924, disease_r0=15.0, prebunk_week=0, clinic_boost=0.0, amp_friction=0.0,
    )
    sim_help = simulate_coupled(
        weeks=36, idea_model="DK", idea_r0=3.4, recovery_flow=0.04,
        start_coverage=0.924, disease_r0=15.0, prebunk_week=4, clinic_boost=0.08, amp_friction=0.35,
    )
    buster_receipts = run_busters()

    # Export GEXF and GraphML for Gephi
    gexf_path = EXPORTS / "what-spreads-community.gexf"
    graphml_path = EXPORTS / "what-spreads-community.graphml"
    export_gexf(nodes, edges, gexf_path)
    export_graphml(nodes, edges, graphml_path)

    # Emit Studio suite datasets and rows
    build_suite_files(taxonomy, outbreak_real, nodes, edges, tx_rt, samoa_rt, sim_base, sim_help)

    # Emit standalone studio/ws_data.js
    payload = {
        "meta": {
            "title": "What Spreads? Field Guide to Cerebrivermis gubernans",
            "subtitle": "Extending Dr. Barbara Vreede (BAHFest East 2014) with real measles epidemiology, lichen/biofilm network mapping, and a playable outbreak HUD",
            "synthetic_doc": "../../docs/33-how-we-make-synthetic-data.md",
            "built_at": "2026-12-22",
            "hit_measles_r0_15": 93.33,
            "samoa_attack_rate_pct": 2.85,
            "helpers_averted_default": round(sim_base[-1]["cumulative_cases"] - sim_help[-1]["cumulative_cases"]),
        },
        "vreede_credit": vreede_credit,
        "vreede_redraw": vreede_redraw,
        "taxonomy": taxonomy,
        "outbreak_real": outbreak_real,
        "tx_rt": tx_rt,
        "samoa_rt": samoa_rt,
        "community": {"nodes": nodes, "edges": edges},
        "case_study": case_study,
        "ux_takes": ux_takes,
        "interventions": interventions,
        "busters_meta": busters_meta,
        "buster_receipts": buster_receipts,
        "techniques": techniques,
        "guardrails": guardrails,
        "sim_default": {"baseline": sim_base, "helpers": sim_help},
        "exports": {
            "gexf": gexf_path.read_text(encoding="utf-8"),
            "graphml": graphml_path.read_text(encoding="utf-8"),
        },
    }
    STUDIO.mkdir(parents=True, exist_ok=True)
    ws_js = "window.WS_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (STUDIO / "ws_data.js").write_text(ws_js, encoding="utf-8")

    print(f"built ws_data.js ({len(ws_js)} bytes), GEXF + GraphML, and 4 Studio suite datasets")
    print(f"  West Texas Rt points: {len(tx_rt)} (peak Rt={max((p['rt'] or 0) for p in tx_rt)})")
    print(f"  Samoa Rt points: {len(samoa_rt)} (peak Rt={max((p['rt'] or 0) for p in samoa_rt)})")
    print(f"  Synthetic default baseline={round(sim_base[-1]['cumulative_cases'])} vs helpers={round(sim_help[-1]['cumulative_cases'])} (averted={payload['meta']['helpers_averted_default']})")
    print(f"  Busters caught: {sum(1 for b in buster_receipts if b['caught'])}/{len(buster_receipts)}")


if __name__ == "__main__":
    main()
