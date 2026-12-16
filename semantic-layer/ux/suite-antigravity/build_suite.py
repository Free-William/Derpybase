#!/usr/bin/env python3
"""Generate and validate all row-driven config and dataset CSVs for DERPYBase C-suite
(semantic-layer/ux/suite-antigravity/), and compile suite_bundle.js so the standalone
Suite + Demo Gallery pages run cleanly both from file:// and over HTTP.

Dataset Row Contract (shared across C-suite forks):
  - rows/datasets.csv
  - rows/fields.csv  (dataset, field, kind: dim|measure|time|geo|parent|label, label, unit, about)
  - data/<id>.csv
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROWS_DIR = ROOT / "rows"
DATA_DIR = ROOT / "data"
ROWS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

VALID_KINDS = {"dim", "measure", "time", "geo", "parent", "label"}


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


# ---------------------------------------------------------------------------
# 1. Core Row-Driven Configs: viz_types, ux_modes, themes, audio
# ---------------------------------------------------------------------------

VIZ_TYPES = [
    dict(viz="bar", label="Ranked Bar", category="Comparison", icon="▊",
         required_kinds="dim+measure", optional_kinds="color:dim|measure,layer2:measure,facet:dim",
         supports_layer2="yes", inspiration="Tableau Public & Power BI core comparison",
         summary="Ranked horizontal or vertical bars with optional Layer 2 benchmark line."),
    dict(viz="lollipop", label="Lollipop Plot", category="Comparison", icon="─●",
         required_kinds="dim+measure", optional_kinds="color:dim,layer2:measure",
         supports_layer2="yes", inspiration="r/dataisbeautiful clean editorial rankings",
         summary="Low-ink stem-and-dot ranking that highlights exact values without heavy bar fill."),
    dict(viz="line", label="Multi-Series Line", category="Trend", icon="∿",
         required_kinds="time+measure", optional_kinds="color:dim,layer2:measure",
         supports_layer2="yes", inspiration="Our World in Data / Tableau Public time stories",
         summary="Clean multi-series trend lines with interactive hover callouts and Layer 2 target band."),
    dict(viz="area_stream", label="Stacked Area / Stream", category="Trend", icon="⛰",
         required_kinds="time+dim+measure", optional_kinds="color:dim",
         supports_layer2="no", inspiration="r/dataisbeautiful energy & music streamgraphs",
         summary="Stacked composition over time showing how category shares evolve together."),
    dict(viz="dual_combo", label="Dual-Layer Bar + Line", category="Multi-Layer", icon="▊∿",
         required_kinds="time+measure+measure", optional_kinds="dim:dim,layer2:measure",
         supports_layer2="yes", inspiration="Power BI executive revenue + margin combo",
         summary="Primary measure as bars on the left axis with a Layer 2 trend line on the right axis."),
    dict(viz="scatter", label="Scatter & Trendline", category="Relationship", icon="⁘",
         required_kinds="measure+measure", optional_kinds="color:dim,size:measure,label:label",
         supports_layer2="yes", inspiration="Gapminder / Tableau Public quadrant analysis",
         summary="Bubble scatter plot with OLS trendline, quadrant medians, and direct hover inspection."),
    dict(viz="heatmap", label="Matrix Heatmap", category="Distribution", icon="▦",
         required_kinds="dim+dim+measure", optional_kinds="time:time",
         supports_layer2="no", inspiration="r/dataisbeautiful transit & climate rhythm matrices",
         summary="Dense 2D tile matrix encoding intensity by perceptually uniform color and crisp cell labels."),
    dict(viz="treemap", label="Hierarchical Treemap", category="Hierarchy", icon="◫",
         required_kinds="parent+measure", optional_kinds="color:dim,label:label",
         supports_layer2="no", inspiration="Tableau Public budget & taxonomy treemaps",
         summary="Space-filling squarified rectangles sized by measure and grouped by parent lineage."),
    dict(viz="sunburst", label="Radial Sunburst", category="Hierarchy", icon="◎",
         required_kinds="parent+measure", optional_kinds="color:dim,label:label",
         supports_layer2="no", inspiration="r/dataisbeautiful tree-of-life & clade rings",
         summary="Concentric hierarchy rings revealing parent-child proportions at a glance."),
    dict(viz="sankey", label="Flow / Sankey", category="Flow", icon="⥤",
         required_kinds="dim+dim+measure", optional_kinds="parent:parent",
         supports_layer2="no", inspiration="r/dataisbeautiful personal finance & cohort flows",
         summary="Weighted curved ribbons tracing volume from source dimension to destination outcome."),
    dict(viz="geo_hex", label="Geo Hex Cartogram", category="Geographic", icon="⬡",
         required_kinds="geo+measure", optional_kinds="color:dim,label:label",
         supports_layer2="no", inspiration="r/dataisbeautiful & NPR equal-area US/World hex maps",
         summary="Offline-ready equal-area hex tile map preventing tiny states or regions from vanishing."),
    dict(viz="waterfall", label="Waterfall Bridge", category="Financial", icon="▙",
         required_kinds="dim+measure", optional_kinds="time:time,layer2:measure",
         supports_layer2="yes", inspiration="Power BI CFO variance & ARR bridge charts",
         summary="Running cumulative bridge distinguishing positive drivers, headwinds, and ending totals."),
    dict(viz="slopegraph", label="Period Slopegraph", category="Change", icon="⤢",
         required_kinds="dim+time+measure", optional_kinds="color:dim",
         supports_layer2="no", inspiration="Tufte / Tableau Public before-and-after slope charts",
         summary="Direct start-to-end slope lines emphasizing rank shifts and net change across periods."),
    dict(viz="small_multiples", label="Small Multiples Grid", category="Facets", icon="⊞",
         required_kinds="dim+time+measure", optional_kinds="color:dim,layer2:measure",
         supports_layer2="yes", inspiration="Tableau Public & NYT trellis trend grids",
         summary="Shared-scale trellis of spark-charts letting every subgroup speak without line spaghetti."),
]

UX_MODES = [
    dict(
        mode="atelier_rail",
        label="Atelier Rail",
        tagline="Minimal 44px right icon spine opening calm slide-over drawers",
        panel_style="slide_drawer",
        shelf_style="compact_drawer",
        canvas_drop_default="on_drag",
        flow_wires_default="false",
        idle_rail_px="44",
        default_theme="paper_studio",
        inspiration="Monument Valley + Civilization VI + Figma",
        about="Visualization owns 80%+ of the viewport; tools stay tucked as a slim right icon rail until clicked.",
    ),
    dict(
        mode="kinetic_deck",
        label="Kinetic Command Deck",
        tagline="Floating right HUD chips + spatial canvas drop zones + live flow wires",
        panel_style="floating_chips",
        shelf_style="inline_hud_pills",
        canvas_drop_default="always_on_drag",
        flow_wires_default="true",
        idle_rail_px="188",
        default_theme="phosphor_arcade",
        inspiration="Factorio + Hades + Balatro",
        about="Tactile game-HUD shelf pills along the right margin with magnetic axis drop targets and live SVG flow lines.",
    ),
]

THEMES = [
    dict(
        theme="paper_studio", label="Paper Studio (Light)", category="clean", is_wild="false",
        bg="#f6f4ef", surface="#ffffff", surface_alt="#ece8df", border="#d6cfc2",
        ink="#17191c", ink_muted="#555c66", accent="#0f62fe", accent_2="#d9480f",
        good="#157347", warn="#b45309", bad="#b42318",
        palette="#0f62fe|#d9480f|#0d9488|#7c3aed|#c2410c|#2563eb|#059669|#be185d",
        contrast_note="AAA ink (#17191c on #f6f4ef = 16.4:1)",
    ),
    dict(
        theme="obsidian_slate", label="Obsidian Slate (Dark)", category="clean", is_wild="false",
        bg="#0d1117", surface="#161b22", surface_alt="#21262d", border="#30363d",
        ink="#f0f6fc", ink_muted="#9da7b3", accent="#38bdf8", accent_2="#f59e0b",
        good="#34d399", warn="#fbbf24", bad="#fb7185",
        palette="#38bdf8|#f59e0b|#34d399|#a78bfa|#fb7185|#60a5fa|#2dd4bf|#f472b6",
        contrast_note="AAA ink (#f0f6fc on #0d1117 = 17.5:1)",
    ),
    dict(
        theme="solarpunk_bento", label="Solarpunk Bento", category="expressive", is_wild="false",
        bg="#eef5ec", surface="#fbfdf9", surface_alt="#dcebd7", border="#a7c4a0",
        ink="#14281d", ink_muted="#3e5948", accent="#1b7a43", accent_2="#c85a17",
        good="#157347", warn="#a16207", bad="#b91c1c",
        palette="#1b7a43|#c85a17|#0e7490|#7e22ce|#b45309|#2563eb|#047857|#be123c",
        contrast_note="AAA ink (#14281d on #eef5ec = 14.2:1)",
    ),
    dict(
        theme="phosphor_arcade", label="Phosphor Arcade", category="expressive", is_wild="false",
        bg="#080c18", surface="#10182b", surface_alt="#192540", border="#2d4373",
        ink="#eef6ff", ink_muted="#94b0d9", accent="#22d3ee", accent_2="#facc15",
        good="#4ade80", warn="#facc15", bad="#f43f5e",
        palette="#22d3ee|#facc15|#fb7185|#a78bfa|#4ade80|#38bdf8|#fb923c|#e879f9",
        contrast_note="AAA ink (#eef6ff on #080c18 = 18.0:1)",
    ),
    dict(
        theme="fever_dream", label="Fever Dream (Wild Stress Theme)", category="wild", is_wild="true",
        bg="#2a043b", surface="#450a5c", surface_alt="#60107a", border="#ff00d4",
        ink="#eaff00", ink_muted="#ff99f0", accent="#00ffea", accent_2="#ff5500",
        good="#39ff14", warn="#ffe600", bad="#ff1744",
        palette="#00ffea|#ff00d4|#eaff00|#ff5500|#39ff14|#ff4081|#40c4ff|#ffd740",
        contrast_note="Intentionally chaotic CRT/tilt theme; Top Anchor stays theme-immune for 1-click/Alt+Shift+R rescue",
    ),
]

AUDIO_CUES = [
    dict(cue="hover", wave="sine", freq_hz="520", freq_end_hz="560", duration_ms="28", gain="0.025", caption="Soft hover tick"),
    dict(cue="drag_start", wave="triangle", freq_hz="340", freq_end_hz="480", duration_ms="65", gain="0.05", caption="Picked up field"),
    dict(cue="drop_snap", wave="triangle", freq_hz="440", freq_end_hz="660", duration_ms="95", gain="0.065", caption="Field snapped into shelf"),
    dict(cue="drop_refuse", wave="sawtooth", freq_hz="210", freq_end_hz="140", duration_ms="120", gain="0.05", caption="Drop refused"),
    dict(cue="filter", wave="sine", freq_hz="580", freq_end_hz="460", duration_ms="70", gain="0.045", caption="Filter toggled"),
    dict(cue="undo", wave="sine", freq_hz="480", freq_end_hz="330", duration_ms="85", gain="0.05", caption="Step undone"),
    dict(cue="view_switch", wave="triangle", freq_hz="392", freq_end_hz="587", duration_ms="90", gain="0.05", caption="View changed"),
    dict(cue="rescue", wave="sine", freq_hz="523", freq_end_hz="784", duration_ms="140", gain="0.07", caption="Clean UX restored"),
]

# ---------------------------------------------------------------------------
# 2. Eight Datasets Following Exact Contract:
#    rows/datasets.csv + rows/fields.csv + data/<id>.csv
# ---------------------------------------------------------------------------

DATASETS: list[dict] = []
FIELDS: list[dict] = []
DATA_TABLES: dict[str, tuple[list[str], list[dict]]] = {}


def add_dataset(meta: dict, fields: list[tuple[str, str, str, str, str]], rows: list[dict]) -> None:
    ds_id = meta["dataset"]
    meta = dict(meta)
    meta["rows_count"] = str(len(rows))
    meta["fields_count"] = str(len(fields))
    DATASETS.append(meta)
    col_names = []
    for fname, kind, label, unit, about in fields:
        assert kind in VALID_KINDS, f"Invalid kind {kind!r} for {ds_id}.{fname}"
        FIELDS.append(dict(dataset=ds_id, field=fname, kind=kind, label=label, unit=unit, about=about))
        col_names.append(fname)
    DATA_TABLES[ds_id] = (col_names, rows)


# Dataset 1: Global Energy Transition (2000-2025)
def build_world_energy():
    regions = [
        ("NA", "North America", 4600, 14, 15.8),
        ("EU", "Europe", 3450, 19, 8.2),
        ("AP", "Asia-Pacific", 5800, 12, 4.9),
        ("LA", "Latin America", 1250, 56, 3.1),
        ("AF", "Africa", 640, 21, 1.3),
        ("ME", "Middle East", 910, 4, 10.6),
    ]
    sources = ["Solar & Wind", "Hydro & Nuclear", "Natural Gas", "Coal & Oil"]
    years = [2005, 2010, 2015, 2020, 2025]
    rows = []
    for code, reg, base_twh, base_ren, base_co2 in regions:
        for yi, yr in enumerate(years):
            growth = 1.0 + yi * (0.14 if code == "AP" else 0.08 if code in ("AF", "ME") else 0.03)
            ren_boost = yi * (6.2 if code == "EU" else 5.1 if code == "NA" else 4.4 if code == "AP" else 3.2)
            # 4 source rows per region-year
            shares = {
                "Solar & Wind": min(48, 2 + yi * (7.5 if code == "EU" else 6.1 if code == "NA" else 5.4 if code == "AP" else 3.0)),
                "Hydro & Nuclear": max(4, base_ren - 2 + yi * 0.5),
                "Natural Gas": 26 + (yi * 1.1 if code != "EU" else -yi * 1.4),
            }
            shares["Coal & Oil"] = max(6, round(100 - sum(shares.values()), 1))
            total_twh = base_twh * growth
            for src in sources:
                twh = round(total_twh * shares[src] / 100.0, 1)
                clean_pct = round(min(92, shares["Solar & Wind"] + shares["Hydro & Nuclear"]), 1)
                co2_int = round(max(45, (490 if src == "Coal & Oil" else 240 if src == "Natural Gas" else 18) * (1 - yi * 0.04)), 1)
                cost_mwh = round(
                    (148 - yi * 26) if src == "Solar & Wind"
                    else (68 + yi * 2) if src == "Hydro & Nuclear"
                    else (74 + yi * 3) if src == "Natural Gas"
                    else (62 + yi * 6),
                    1,
                )
                rows.append(dict(
                    year=str(yr),
                    region_code=code,
                    region=reg,
                    source=src,
                    generation_twh=str(twh),
                    clean_share_pct=str(clean_pct),
                    carbon_intensity=str(co2_int),
                    lcoe_usd=str(cost_mwh),
                    record_label=f"{reg} · {src} ({yr})",
                ))
    add_dataset(
        dict(
            dataset="world_energy",
            title="Global Energy Transition (2005–2025)",
            category="Climate & Energy",
            provenance="Synthetic showcase modeled on Our World in Data / Ember electricity trends",
            license="CC0 1.0 (Synthetic Showcase)",
            inspiration="r/dataisbeautiful & Our World in Data energy transition galleries",
            synthetic="true",
            description="Regional electricity generation by energy source over two decades, pairing TWh output, clean-grid share, carbon intensity, and levelized cost.",
            default_viz="area_stream",
            default_x="year",
            default_y="generation_twh",
            default_color="source",
            default_size="carbon_intensity",
            default_layer2="clean_share_pct",
        ),
        [
            ("year", "time", "Year", "year", "Five-year observation milestone from 2005 to 2025."),
            ("region_code", "geo", "Region Code", "code", "Macro-region identifier (NA, EU, AP, LA, AF, ME) for world region cartogram."),
            ("region", "dim", "World Region", "", "Geographic macro-region grouping power grids."),
            ("source", "dim", "Energy Source", "", "Primary generation technology family."),
            ("generation_twh", "measure", "Generation", "TWh", "Annual electricity generated in terawatt-hours."),
            ("clean_share_pct", "measure", "Clean Grid Share", "%", "Share of regional generation from renewables and nuclear."),
            ("carbon_intensity", "measure", "Carbon Intensity", "gCO2/kWh", "Lifecycle grams of CO2 equivalent per kilowatt-hour."),
            ("lcoe_usd", "measure", "Levelized Cost", "USD/MWh", "Estimated utility-scale levelized generation cost."),
            ("record_label", "label", "Observation Label", "", "Human-readable region, source, and year identifier."),
        ],
        rows,
    )


# Dataset 2: Mini Tree of Life (Taxonomy Hierarchy — inspired by Open Tree of Life + CoL!)
def build_tree_of_life():
    # (clade, parent_clade, domain, species_k, described_pct, oldest_mya, threat_pct)
    clades = [
        ("Arthropoda (Insects & Relatives)", "Animalia", "Eukaryota", 1302.0, 24.0, 540, 14.2),
        ("Mollusca (Snails, Octopuses)", "Animalia", "Eukaryota", 85.0, 42.0, 545, 22.8),
        ("Chordata: Fishes", "Animalia", "Eukaryota", 36.2, 82.0, 518, 25.4),
        ("Chordata: Birds", "Animalia", "Eukaryota", 11.1, 98.0, 150, 13.5),
        ("Chordata: Reptiles & Amphibians", "Animalia", "Eukaryota", 20.6, 86.0, 360, 31.7),
        ("Chordata: Mammals", "Animalia", "Eukaryota", 6.6, 97.0, 225, 26.8),
        ("Cnidaria & Marine Inverts", "Animalia", "Eukaryota", 58.5, 48.0, 580, 29.1),
        ("Flowering Plants (Angiosperms)", "Plantae", "Eukaryota", 304.0, 81.0, 135, 39.4),
        ("Bryophytes (Mosses & Liverworts)", "Plantae", "Eukaryota", 21.8, 72.0, 470, 18.6),
        ("Ferns & Gymnosperms", "Plantae", "Eukaryota", 13.2, 89.0, 390, 33.2),
        ("Green & Red Algae", "Plantae", "Eukaryota", 18.4, 51.0, 1200, 11.4),
        ("Ascomycota (Sac Fungi)", "Fungi", "Eukaryota", 93.0, 11.0, 420, 12.0),
        ("Basidiomycota (Mushrooms & Rusts)", "Fungi", "Eukaryota", 51.4, 16.0, 400, 15.8),
        ("Early-Diverging Fungi", "Fungi", "Eukaryota", 11.2, 8.0, 900, 9.5),
        ("Protists & Chromista", "SAR & Protista", "Eukaryota", 74.5, 19.0, 1600, 8.2),
        ("Proteobacteria", "Bacteria", "Prokaryota", 16.4, 4.5, 2800, 1.2),
        ("Actinomycetota & Firmicutes", "Bacteria", "Prokaryota", 14.8, 5.2, 3100, 1.0),
        ("Cyanobacteria", "Bacteria", "Prokaryota", 5.8, 12.0, 2700, 2.4),
        ("Euryarchaeota & Asgard Archaea", "Archaea", "Prokaryota", 1.9, 3.0, 3400, 0.8),
    ]
    rows = []
    for clade, parent, domain, sp_k, desc_pct, mya, threat in clades:
        rows.append(dict(
            clade=clade,
            kingdom=parent,
            domain=domain,
            described_species_k=str(sp_k),
            catalogued_pct=str(desc_pct),
            origin_mya=str(mya),
            threatened_pct=str(threat),
            display_name=f"{clade} [{parent}]",
        ))
    add_dataset(
        dict(
            dataset="tree_of_life",
            title="Living Clades: Mini Tree of Life",
            category="Biology & Taxonomy",
            provenance="Curated taxonomic summary inspired by Catalogue of Life (COL25) & Open Tree of Life (ott3.7.4)",
            license="CC0 1.0 (Curated Summary)",
            inspiration="r/dataisbeautiful & Tableau Public biodiversity treemaps and sunbursts",
            synthetic="true",
            description="Major clades of life with parent kingdom lineage, described species counts (thousands), estimated discovery completeness, evolutionary origin age, and conservation threat share.",
            default_viz="treemap",
            default_x="kingdom",
            default_y="described_species_k",
            default_color="kingdom",
            default_size="described_species_k",
            default_layer2="threatened_pct",
        ),
        [
            ("clade", "dim", "Clade", "", "Major taxonomic clade or phylum group."),
            ("kingdom", "parent", "Parent Kingdom", "", "Parent taxonomic kingdom for hierarchical treemap, sunburst, and flow layouts."),
            ("domain", "dim", "Superdomain", "", "Eukaryota vs Prokaryota high-level split."),
            ("described_species_k", "measure", "Described Species", "k species", "Approximate thousands of formally described species."),
            ("catalogued_pct", "measure", "Estimated Catalogued", "%", "Estimated share of true extant species currently described."),
            ("origin_mya", "measure", "Clade Origin", "Mya", "Approximate millions of years ago the clade diverged."),
            ("threatened_pct", "measure", "Threatened Share", "%", "Indicative share of assessed species facing elevated extinction risk."),
            ("display_name", "label", "Clade Label", "", "Clade and parent kingdom display text."),
        ],
        rows,
    )


# Dataset 3: Open University Learning Cohorts (OULAD-shaped showcase)
def build_oulad_cohorts():
    modules = ["AAA (Humanities)", "BBB (Social Sci)", "CCC (STEM)", "DDD (Computing)", "EEE (Tech)", "FFF (Math)", "GGG (Prep)"]
    outcomes = ["Distinction", "Pass", "Fail", "Withdrawn"]
    semesters = ["2013B", "2013J", "2014B", "2014J"]
    rows = []
    weights = {
        "AAA (Humanities)": (0.14, 0.56, 0.11, 0.19, 820, 74),
        "BBB (Social Sci)": (0.10, 0.44, 0.19, 0.27, 610, 68),
        "CCC (STEM)": (0.12, 0.34, 0.18, 0.36, 980, 65),
        "DDD (Computing)": (0.09, 0.37, 0.21, 0.33, 910, 63),
        "EEE (Tech)": (0.15, 0.48, 0.14, 0.23, 870, 72),
        "FFF (Math)": (0.11, 0.41, 0.20, 0.28, 1140, 69),
        "GGG (Prep)": (0.16, 0.52, 0.15, 0.17, 540, 76),
    }
    for mi, mod in enumerate(modules):
        d_w, p_w, f_w, w_w, base_clicks, base_score = weights[mod]
        out_w = {"Distinction": d_w, "Pass": p_w, "Fail": f_w, "Withdrawn": w_w}
        for si, sem in enumerate(semesters):
            cohort_size = 760 + ((mi * 137 + si * 91) % 520)
            for oi, out in enumerate(outcomes):
                n = max(18, int(round(cohort_size * out_w[out] * (0.94 + si * 0.03))))
                clicks = int(base_clicks * (1.45 if out == "Distinction" else 1.05 if out == "Pass" else 0.58 if out == "Fail" else 0.24))
                score = round(min(98, max(22, base_score + (16 if out == "Distinction" else 4 if out == "Pass" else -21 if out == "Fail" else -34) + si * 0.8)), 1)
                rows.append(dict(
                    semester=sem,
                    module=mod,
                    final_result=out,
                    students=str(n),
                    avg_vle_clicks=str(clicks),
                    avg_score=str(score),
                    completion_rate=str(round((d_w + p_w) * 100, 1)),
                    cohort_label=f"{mod} → {out} ({sem})",
                ))
    add_dataset(
        dict(
            dataset="oulad_cohorts",
            title="Open University Learning Cohorts (OULAD Sample)",
            category="Education",
            provenance="Compact synthetic summary shaped like OULAD (UCI 349, CC BY 4.0) for fast browser exploration",
            license="CC0 1.0 (Synthetic OULAD-shaped Showcase)",
            inspiration="Power BI Education Analytics & Sankey retention flow stories",
            synthetic="true",
            description="Course module cohorts across four academic presentations showing student flows into Distinction, Pass, Fail, and Withdrawn outcomes alongside VLE clicks and scores.",
            default_viz="sankey",
            default_x="module",
            default_y="students",
            default_color="final_result",
            default_size="avg_vle_clicks",
            default_layer2="avg_score",
        ),
        [
            ("semester", "time", "Presentation", "term", "Academic cohort presentation (2013B–2014J)."),
            ("module", "dim", "Course Module", "", "Academic course code and discipline."),
            ("final_result", "dim", "Final Outcome", "", "Student final standing: Distinction, Pass, Fail, or Withdrawn."),
            ("students", "measure", "Students", "learners", "Count of enrolled learners in the module-outcome cohort."),
            ("avg_vle_clicks", "measure", "Avg VLE Clicks", "clicks", "Mean virtual learning environment interactions per student."),
            ("avg_score", "measure", "Mean Assessment Score", "pts", "Average weighted assessment score out of 100."),
            ("completion_rate", "measure", "Pass + Distinction Rate", "%", "Share of module learners achieving Pass or Distinction."),
            ("cohort_label", "label", "Cohort Label", "", "Combined module, outcome, and presentation string."),
        ],
        rows,
    )


# Dataset 4: US States Climate & Renewables Hex Atlas (50 states + DC)
def build_us_climate_hex():
    states = [
        ("WA", "Washington", "West", 84, 7.6, 51, 11.4),
        ("OR", "Oregon", "West", 71, 8.9, 53, 12.1),
        ("CA", "California", "West", 61, 8.1, 61, 24.8),
        ("NV", "Nevada", "West", 41, 11.4, 58, 14.5),
        ("ID", "Idaho", "West", 76, 9.2, 46, 10.6),
        ("MT", "Montana", "West", 54, 10.5, 44, 11.9),
        ("WY", "Wyoming", "West", 29, 12.1, 43, 11.2),
        ("UT", "Utah", "West", 21, 11.8, 50, 11.0),
        ("AZ", "Arizona", "West", 24, 10.2, 64, 13.8),
        ("CO", "Colorado", "West", 43, 11.0, 48, 14.1),
        ("NM", "New Mexico", "West", 49, 11.5, 56, 13.4),
        ("AK", "Alaska", "West", 31, 8.4, 29, 23.6),
        ("HI", "Hawaii", "West", 39, 9.6, 72, 38.2),
        ("ND", "North Dakota", "Midwest", 44, 10.8, 41, 11.1),
        ("SD", "South Dakota", "Midwest", 83, 11.6, 46, 12.4),
        ("NE", "Nebraska", "Midwest", 38, 10.9, 49, 11.5),
        ("KS", "Kansas", "Midwest", 52, 11.7, 55, 13.3),
        ("MN", "Minnesota", "Midwest", 37, 9.4, 42, 14.2),
        ("IA", "Iowa", "Midwest", 65, 11.9, 48, 13.1),
        ("MO", "Missouri", "Midwest", 16, 10.1, 55, 12.6),
        ("WI", "Wisconsin", "Midwest", 18, 9.3, 44, 15.8),
        ("IL", "Illinois", "Midwest", 22, 9.7, 52, 15.1),
        ("MI", "Michigan", "Midwest", 19, 8.8, 46, 18.2),
        ("IN", "Indiana", "Midwest", 17, 9.9, 52, 14.7),
        ("OH", "Ohio", "Midwest", 12, 9.5, 51, 14.9),
        ("TX", "Texas", "South", 35, 13.8, 66, 14.4),
        ("OK", "Oklahoma", "South", 46, 11.2, 60, 12.2),
        ("AR", "Arkansas", "South", 15, 10.6, 61, 12.1),
        ("LA", "Louisiana", "South", 9, 12.9, 67, 11.8),
        ("MS", "Mississippi", "South", 11, 11.4, 64, 13.0),
        ("AL", "Alabama", "South", 14, 10.8, 63, 14.3),
        ("TN", "Tennessee", "South", 20, 10.0, 58, 12.5),
        ("KY", "Kentucky", "South", 10, 10.3, 56, 12.4),
        ("GA", "Georgia", "South", 19, 10.9, 64, 13.9),
        ("FL", "Florida", "South", 13, 11.8, 72, 14.8),
        ("SC", "South Carolina", "South", 16, 10.4, 63, 13.7),
        ("NC", "North Carolina", "South", 23, 10.1, 60, 13.5),
        ("VA", "Virginia", "South", 21, 9.8, 56, 14.0),
        ("WV", "West Virginia", "South", 8, 9.1, 52, 13.6),
        ("MD", "Maryland", "South", 24, 9.6, 55, 16.4),
        ("DE", "Delaware", "South", 18, 9.5, 56, 15.6),
        ("DC", "District of Columbia", "South", 34, 8.2, 57, 16.9),
        ("PA", "Pennsylvania", "Northeast", 14, 9.4, 50, 16.8),
        ("NJ", "New Jersey", "Northeast", 22, 9.0, 54, 17.6),
        ("NY", "New York", "Northeast", 36, 8.5, 47, 21.4),
        ("CT", "Connecticut", "Northeast", 19, 8.7, 50, 26.1),
        ("RI", "Rhode Island", "Northeast", 28, 8.9, 51, 25.4),
        ("MA", "Massachusetts", "Northeast", 31, 8.4, 49, 27.2),
        ("VT", "Vermont", "Northeast", 99, 7.9, 44, 20.6),
        ("NH", "New Hampshire", "Northeast", 29, 8.1, 45, 23.1),
        ("ME", "Maine", "Northeast", 79, 8.6, 43, 22.8),
    ]
    rows = [
        dict(
            state_code=code, state_name=name, census_region=reg,
            renewable_pct=str(ren), avg_mwh_per_capita=str(mwh),
            mean_temp_f=str(temp), retail_cents_kwh=str(cents),
            state_label=f"{name} ({code})",
        )
        for code, name, reg, ren, mwh, temp, cents in states
    ]
    add_dataset(
        dict(
            dataset="us_climate_hex",
            title="US States Renewables & Grid Atlas",
            category="Geographic",
            provenance="Synthetic state-level profile inspired by EIA / NPR equal-area hex cartograms",
            license="CC0 1.0 (Synthetic Showcase)",
            inspiration="r/dataisbeautiful & Tableau Public US hex tile maps",
            synthetic="true",
            description="All 50 US states plus DC with renewable electricity share, per-capita consumption, mean temperature, and retail electricity price.",
            default_viz="geo_hex",
            default_x="state_code",
            default_y="renewable_pct",
            default_color="census_region",
            default_size="avg_mwh_per_capita",
            default_layer2="retail_cents_kwh",
        ),
        [
            ("state_code", "geo", "State Code", "USPS", "Two-letter USPS state abbreviation mapped to equal-area hex tiles."),
            ("state_name", "dim", "State", "", "Full US state or district name."),
            ("census_region", "dim", "Census Region", "", "US Census macro-region (West, Midwest, South, Northeast)."),
            ("renewable_pct", "measure", "Renewable Share", "%", "Share of in-state electricity generation from renewable sources."),
            ("avg_mwh_per_capita", "measure", "Use per Capita", "MWh", "Annual electricity consumption per resident."),
            ("mean_temp_f", "measure", "Mean Temp", "°F", "Annual average ambient temperature."),
            ("retail_cents_kwh", "measure", "Retail Price", "¢/kWh", "Average residential retail electricity price."),
            ("state_label", "label", "State Label", "", "State name and abbreviation."),
        ],
        rows,
    )


# Dataset 5: Specialty Coffee Trade & Cupping Atlas (Tableau Public Iron Viz inspired!)
def build_coffee_flavor_supply():
    lots = [
        ("Yirgacheffe Washed", "East Africa", "Ethiopia", "Washed", "Floral & Bergamot", 88.6, 1950, 9.4, 420),
        ("Sidama Natural", "East Africa", "Ethiopia", "Natural", "Blueberry & Jasmine", 89.2, 2050, 10.1, 310),
        ("Nyeri AA", "East Africa", "Kenya", "Washed", "Blackcurrant & Citrus", 88.9, 1820, 11.2, 280),
        ("Kirinyaga Peaberry", "East Africa", "Kenya", "Washed", "Grapefruit & Cane", 87.8, 1750, 10.6, 190),
        ("Huila Pink Bourbon", "Andes", "Colombia", "Washed", "Blood Orange & Honey", 88.4, 1880, 9.8, 510),
        ("Cauca Honey", "Andes", "Colombia", "Honey", "Stone Fruit & Caramel", 87.1, 1790, 8.6, 460),
        ("Nariño Caturra", "Andes", "Colombia", "Natural", "Plum & Dark Cocoa", 87.9, 2020, 9.5, 340),
        ("Cajamarca Organic", "Andes", "Peru", "Washed", "Milk Chocolate & Pear", 85.8, 1680, 7.2, 490),
        ("Antigua Bourbon", "Central America", "Guatemala", "Washed", "Cocoa & Toasted Almond", 86.7, 1550, 8.1, 410),
        ("Huehuetenango Pacamara", "Central America", "Guatemala", "Honey", "Peach & Brown Sugar", 87.6, 1720, 9.1, 290),
        ("Tarrazú Red Honey", "Central America", "Costa Rica", "Honey", "Tangerine & Toffee", 87.4, 1690, 9.3, 330),
        ("Boquete Geisha", "Central America", "Panama", "Washed", "Jasmine & White Peach", 92.4, 1780, 28.5, 65),
        ("Sul de Minas Pulped", "Brazil", "Brazil", "Natural", "Hazelnut & Milk Choc", 84.3, 1150, 5.8, 980),
        ("Cerrado Natural", "Brazil", "Brazil", "Natural", "Roast Almond & Fudge", 83.9, 1080, 5.4, 1120),
        ("Gayo Wet-Hulled", "Asia-Pacific", "Indonesia", "Wet-Hulled", "Cedar & Dark Spice", 84.9, 1450, 6.9, 540),
        ("Kintamani Natural", "Asia-Pacific", "Indonesia", "Natural", "Mandarin & Clove", 86.1, 1400, 7.6, 260),
    ]
    rows = [
        dict(
            lot_name=name, belt=belt, origin=origin, process=proc, tasting_note=note,
            cupping_score=str(score), elevation_m=str(elev), fob_price_kg=str(price),
            export_tons=str(tons), lot_label=f"{name} ({origin})",
        )
        for name, belt, origin, proc, note, score, elev, price, tons in lots
    ]
    add_dataset(
        dict(
            dataset="coffee_flavor_supply",
            title="Specialty Coffee Cupping & Trade Atlas",
            category="Food & Trade",
            provenance="Synthetic specialty-lot catalog modeled on CQI cupping scores & green-coffee FOB trade",
            license="CC0 1.0 (Synthetic Showcase)",
            inspiration="Tableau Public Iron Viz culinary & origin storytelling",
            synthetic="true",
            description="Micro-lot specialty coffees linking growing belt, origin, processing method, elevation, cupping score, export volume, and green FOB price.",
            default_viz="scatter",
            default_x="elevation_m",
            default_y="cupping_score",
            default_color="belt",
            default_size="export_tons",
            default_layer2="fob_price_kg",
        ),
        [
            ("lot_name", "dim", "Coffee Lot", "", "Named regional micro-lot."),
            ("belt", "parent", "Growing Belt", "", "Coffee belt macro-region for hierarchy and color grouping."),
            ("origin", "dim", "Origin Country", "", "Producing country."),
            ("process", "dim", "Process Method", "", "Post-harvest cherry processing style (Washed, Natural, Honey, Wet-Hulled)."),
            ("tasting_note", "dim", "Primary Flavor", "", "Signature cupping aroma and flavor descriptor."),
            ("cupping_score", "measure", "Cupping Score", "pts", "Specialty Coffee Association 100-point sensory quality score."),
            ("elevation_m", "measure", "Elevation", "m", "Farm altitude in meters above sea level."),
            ("fob_price_kg", "measure", "FOB Green Price", "USD/kg", "Free-on-board green coffee export price per kilogram."),
            ("export_tons", "measure", "Export Volume", "tons", "Annual specialty export tonnage for the regional lot."),
            ("lot_label", "label", "Lot Label", "", "Lot name with origin country."),
        ],
        rows,
    )


# Dataset 6: SaaS Quarterly Revenue Bridge & Retention (Power BI CFO Dashboard!)
def build_saas_waterfall():
    steps = [
        ("2025-Q1", "Opening ARR", "Baseline", 18.4, 71.0, 108.0),
        ("2025-Q1", "New Enterprise", "Growth", 4.6, 73.5, 112.0),
        ("2025-Q1", "Seat Expansion", "Growth", 3.1, 75.2, 116.0),
        ("2025-Q1", "Tier Upgrades", "Growth", 1.8, 76.0, 118.0),
        ("2025-Q1", "Contraction", "Headwind", -1.4, 74.8, 114.0),
        ("2025-Q1", "Logo Churn", "Headwind", -1.9, 73.9, 111.0),
        ("2025-Q2", "New Self-Serve", "Growth", 2.9, 76.4, 115.0),
        ("2025-Q2", "Partner Channel", "Growth", 2.4, 77.8, 119.0),
        ("2025-Q2", "FX & Discounts", "Headwind", -0.8, 77.1, 117.0),
        ("2025-Q3", "AI Module Upsell", "Growth", 3.9, 79.4, 123.0),
        ("2025-Q3", "Renewal Slippage", "Headwind", -1.1, 78.9, 121.0),
        ("2025-Q4", "Annual Multi-Year", "Growth", 4.2, 81.2, 125.0),
    ]
    rows = [
        dict(
            quarter=q, driver=drv, driver_type=kind,
            arr_delta_m=str(delta), gross_margin_pct=str(gm), net_retention_pct=str(nrr),
            step_label=f"{drv} ({q})",
        )
        for q, drv, kind, delta, gm, nrr in steps
    ]
    add_dataset(
        dict(
            dataset="saas_waterfall",
            title="SaaS ARR Bridge & Margin Trajectory",
            category="Finance & Executive",
            provenance="Synthetic SaaS CFO bridge crafted for Power BI waterfall & dual-axis combo showcases",
            license="CC0 1.0 (Synthetic Showcase)",
            inspiration="Power BI Data Stories executive finance & ARR bridge dashboards",
            synthetic="true",
            description="Signed quarterly ARR waterfall components paired with gross margin and net dollar retention trends.",
            default_viz="waterfall",
            default_x="driver",
            default_y="arr_delta_m",
            default_color="driver_type",
            default_size="net_retention_pct",
            default_layer2="gross_margin_pct",
        ),
        [
            ("quarter", "time", "Quarter", "Q", "Fiscal quarter from 2025-Q1 through 2025-Q4."),
            ("driver", "dim", "ARR Driver", "", "Named revenue bridge step."),
            ("driver_type", "dim", "Driver Category", "", "Baseline, Growth, or Headwind classification."),
            ("arr_delta_m", "measure", "ARR Delta", "$M", "Signed change in Annual Recurring Revenue in millions USD."),
            ("gross_margin_pct", "measure", "Gross Margin", "%", "Non-GAAP software gross margin percentage."),
            ("net_retention_pct", "measure", "Net Dollar Retention", "%", "Trailing twelve-month cohort net revenue retention."),
            ("step_label", "label", "Step Label", "", "Bridge driver and fiscal quarter."),
        ],
        rows,
    )


# Dataset 7: Metro Transit Rhythms (Heatmap, Small Multiples, Slopegraph)
def build_transit_rhythms():
    lines = ["Blue Express", "Red Orbital", "Green Harbor", "Amber Crosstown", "Silver Airport"]
    hours = ["06:00", "08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "20:00", "22:00"]
    rows = []
    profiles = {
        "Blue Express": [18, 86, 42, 39, 44, 68, 92, 41, 19],
        "Red Orbital": [14, 71, 48, 52, 55, 64, 78, 49, 26],
        "Green Harbor": [11, 52, 38, 49, 58, 63, 66, 52, 31],
        "Amber Crosstown": [16, 68, 45, 47, 49, 61, 74, 38, 17],
        "Silver Airport": [29, 54, 61, 58, 63, 66, 60, 48, 34],
    }
    for li, line in enumerate(lines):
        for hi, hr in enumerate(hours):
            riders = profiles[line][hi]
            on_time = round(max(76.0, 97.5 - riders * 0.14 - (li * 0.6)), 1)
            headway = round(max(2.5, 11.5 - riders * 0.08), 1)
            rows.append(dict(
                hour_slot=hr,
                transit_line=line,
                day_band=("Morning Peak" if hi <= 1 else "Midday" if hi <= 4 else "Evening Peak" if hi <= 6 else "Night"),
                riders_k=str(riders),
                on_time_pct=str(on_time),
                headway_min=str(headway),
                slot_label=f"{line} @ {hr}",
            ))
    add_dataset(
        dict(
            dataset="transit_rhythms",
            title="Metro Transit Ridership & Reliability Rhythms",
            category="Urban & Civic",
            provenance="Synthetic hourly metro pulse modeled on civic GTFS & r/dataisbeautiful transit heatmaps",
            license="CC0 1.0 (Synthetic Showcase)",
            inspiration="r/dataisbeautiful urban transit matrices & NYT small multiples",
            synthetic="true",
            description="Hourly ridership intensity (thousands), on-time reliability, and train headway across five metro rail corridors.",
            default_viz="heatmap",
            default_x="hour_slot",
            default_y="riders_k",
            default_color="transit_line",
            default_size="headway_min",
            default_layer2="on_time_pct",
        ),
        [
            ("hour_slot", "time", "Hour of Day", "hr", "Two-hour operating window across the transit day."),
            ("transit_line", "dim", "Metro Line", "", "Named rapid transit corridor."),
            ("day_band", "dim", "Service Window", "", "Morning Peak, Midday, Evening Peak, or Night band."),
            ("riders_k", "measure", "Ridership", "k riders", "Thousands of boardings during the operating window."),
            ("on_time_pct", "measure", "On-Time Rate", "%", "Share of departures within two minutes of schedule."),
            ("headway_min", "measure", "Avg Headway", "min", "Average minutes between consecutive trains."),
            ("slot_label", "label", "Window Label", "", "Corridor and operating hour label."),
        ],
        rows,
    )


# Dataset 8: Wide Enterprise Telemetry (320 Fields! — U5 Usability Floor Stress Test!)
def build_wide_telemetry_320():
    # 320 fields across 6 logical domains (layer prefixes in label/about)
    fields: list[tuple[str, str, str, str, str]] = [
        ("month", "time", "Month", "month", "Core Layer · Monthly reporting period."),
        ("region_code", "geo", "Region Code", "code", "Core Layer · Macro-region geo code (NA, EU, AP, LA, AF, ME)."),
        ("business_unit", "dim", "Business Unit", "", "Core Layer · Enterprise operating division."),
        ("plan_tier", "dim", "Plan Tier", "", "Core Layer · Subscription tier (Core, Growth, Enterprise)."),
        ("record_id", "label", "Record ID", "", "Core Layer · Row display identifier."),
        ("paid_amount", "measure", "Paid Amount", "USD", "Finance Layer · Settled net invoice amount (U5 T02 canonical field)."),
        ("billed_amount", "measure", "Billed Amount", "USD", "Finance Layer · Gross billed charges prior to adjustments."),
        ("target_amount", "measure", "Target Amount", "USD", "Finance Layer · Monthly budget target for Layer 2 comparison."),
    ]
    domains = [
        ("fin", "Finance Layer", "USD"),
        ("ops", "Operations Layer", "ms"),
        ("sec", "Security Layer", "events"),
        ("cx", "Customer Layer", "pts"),
        ("ml", "Model Telemetry Layer", "tokens"),
        ("sup", "Supply Layer", "units"),
    ]
    # Add 312 structured metric/dimension fields -> total 320 fields!
    idx = 0
    while len(fields) < 320:
        d_code, d_name, d_unit = domains[idx % len(domains)]
        num = (idx // len(domains)) + 1
        if idx % 9 == 0:
            fname = f"{d_code}_segment_{num:02d}"
            fields.append((fname, "dim", f"{d_name}: Segment {num:02d}", "", f"{d_name} · Categorical grouping dimension #{num:02d}."))
        else:
            fname = f"{d_code}_metric_{num:02d}"
            fields.append((fname, "measure", f"{d_name}: Metric {num:02d}", d_unit, f"{d_name} · Telemetry measure #{num:02d} in {d_unit}."))
        idx += 1

    months = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"]
    units = [("NA", "Cloud Core"), ("EU", "Data Fabric"), ("AP", "Edge Runtime"), ("LA", "Studio UX")]
    tiers = ["Core", "Growth", "Enterprise"]
    rows = []
    for mi, mo in enumerate(months):
        for ui, (geo, bu) in enumerate(units):
            tier = tiers[(mi + ui) % len(tiers)]
            paid = round(140000 + ui * 38000 + mi * 12500 + ((mi * 17 + ui * 31) % 9) * 3200, 0)
            billed = round(paid * 1.12, 0)
            target = round(150000 + ui * 35000 + mi * 11000, 0)
            r = dict(
                month=mo, region_code=geo, business_unit=bu, plan_tier=tier,
                record_id=f"{bu} · {mo}",
                paid_amount=str(int(paid)), billed_amount=str(int(billed)), target_amount=str(int(target)),
            )
            for fi, (fname, kind, _lbl, _u, _ab) in enumerate(fields[8:], start=1):
                if kind == "dim":
                    r[fname] = f"Grp-{((fi + mi + ui) % 4) + 1}"
                else:
                    val = round(100 + ((fi * 37 + mi * 19 + ui * 53) % 850) + mi * 12.5, 1)
                    r[fname] = str(val)
            rows.append(r)

    add_dataset(
        dict(
            dataset="wide_telemetry_320",
            title="Enterprise Telemetry Stress Fixture (320 Fields)",
            category="Scale & U5 Floor",
            provenance="Synthetic 320-field, 6-layer stress dataset built for DERPYBase U5 usability-floor testing",
            license="CC0 1.0 (Synthetic U5 Fixture)",
            inspiration="DERPYBase testing/usability T01/T02 (300+ fields, 2+ layers)",
            synthetic="true",
            description="320 typed fields across 6 semantic layers (Finance, Operations, Security, Customer, Model Telemetry, Supply) proving fast search, kind-filtering, pinning, and Layer 2 authoring at scale.",
            default_viz="dual_combo",
            default_x="month",
            default_y="paid_amount",
            default_color="business_unit",
            default_size="billed_amount",
            default_layer2="target_amount",
        ),
        fields,
        rows,
    )


build_world_energy()
build_tree_of_life()
build_oulad_cohorts()
build_us_climate_hex()
build_coffee_flavor_supply()
build_saas_waterfall()
build_transit_rhythms()
build_wide_telemetry_320()

# ---------------------------------------------------------------------------
# 3. 24-Card Curated Demo Gallery (rows/gallery.csv)
# ---------------------------------------------------------------------------

GALLERY = [
    dict(id="g01", title="How Global Electricity Mix Shifted (2005–2025)", dataset="world_energy", viz="area_stream",
         x="year", y="generation_twh", color="source", size="", layer2="", ux_mode="atelier_rail", theme="paper_studio",
         inspiration="Our World in Data / r/dataisbeautiful", badge="Trend Showcase",
         blurb="Solar & Wind surge across every grid while coal plateaus — click any band to isolate a source."),
    dict(id="g02", title="Regional Clean-Grid Leaderboard vs Carbon Intensity", dataset="world_energy", viz="dual_combo",
         x="year", y="generation_twh", color="region", size="", layer2="clean_share_pct", ux_mode="kinetic_deck", theme="phosphor_arcade",
         inspiration="Power BI Dual-Axis Executive Story", badge="Multi-Layer",
         blurb="Pairs total generation bars with a Layer 2 clean-share line on the right axis."),
    dict(id="g03", title="Electricity Output Across Six World Regions", dataset="world_energy", viz="geo_hex",
         x="region_code", y="generation_twh", color="region", size="", layer2="", ux_mode="atelier_rail", theme="solarpunk_bento",
         inspiration="r/dataisbeautiful Equal-Area World Cartogram", badge="Geographic",
         blurb="Equal-area regional hex cartogram showing total TWh without Mercator distortion."),
    dict(id="g04", title="Decarbonization Trajectories by Region", dataset="world_energy", viz="small_multiples",
         x="year", y="clean_share_pct", color="region", size="", layer2="", ux_mode="atelier_rail", theme="obsidian_slate",
         inspiration="NYT & Tableau Public Trellis Grids", badge="Small Multiples",
         blurb="Shared-scale trellis reveals Europe and Latin America's lead without tangled line spaghetti."),
    dict(id="g05", title="Cost vs Carbon Intensity Trade-Off", dataset="world_energy", viz="scatter",
         x="lcoe_usd", y="carbon_intensity", color="source", size="generation_twh", layer2="", ux_mode="kinetic_deck", theme="obsidian_slate",
         inspiration="Gapminder / Tableau Public Quadrant", badge="Relationship",
         blurb="Bubble scatter exposing the collapse in solar/wind LCOE alongside near-zero lifecycle carbon."),
    dict(id="g06", title="Start vs End Clean Share Slopegraph", dataset="world_energy", viz="slopegraph",
         x="year", y="clean_share_pct", color="region", size="", layer2="", ux_mode="atelier_rail", theme="paper_studio",
         inspiration="Edward Tufte / Tableau Public Slope", badge="Change",
         blurb="Compares 2005 vs 2025 directly so the steepest regional grid pivots leap off the page."),

    dict(id="g07", title="The Living Tree of Life: Species by Clade", dataset="tree_of_life", viz="treemap",
         x="kingdom", y="described_species_k", color="kingdom", size="described_species_k", layer2="", ux_mode="atelier_rail", theme="solarpunk_bento",
         inspiration="Catalogue of Life & Open Tree of Life", badge="Hierarchy",
         blurb="Arthropods dominate described species — hover any clade for discovery completeness and divergence age."),
    dict(id="g08", title="Biodiversity Sunburst: Kingdoms to Clades", dataset="tree_of_life", viz="sunburst",
         x="kingdom", y="described_species_k", color="kingdom", size="", layer2="", ux_mode="kinetic_deck", theme="phosphor_arcade",
         inspiration="r/dataisbeautiful Radial Taxonomy Rings", badge="Radial Hierarchy",
         blurb="Concentric sunburst tracing Superkingdoms to clades with interactive slice filtering."),
    dict(id="g09", title="Conservation Threat vs Clade Age", dataset="tree_of_life", viz="lollipop",
         x="clade", y="threatened_pct", color="kingdom", size="", layer2="catalogued_pct", ux_mode="atelier_rail", theme="paper_studio",
         inspiration="r/dataisbeautiful Editorial Lollipop", badge="Editorial Rank",
         blurb="Low-ink lollipop plot ranking threatened species share across vertebrates, plants, and fungi."),
    dict(id="g10", title="Discovery Completeness vs Evolutionary Age", dataset="tree_of_life", viz="scatter",
         x="origin_mya", y="catalogued_pct", color="kingdom", size="described_species_k", layer2="", ux_mode="kinetic_deck", theme="obsidian_slate",
         inspiration="Tableau Public Scientific Scatter", badge="Relationship",
         blurb="Birds and mammals are ~98% catalogued while ancient microbial and fungal clades remain largely uncharted."),

    dict(id="g11", title="OULAD Student Flow: Module → Final Standing", dataset="oulad_cohorts", viz="sankey",
         x="module", y="students", color="final_result", size="", layer2="", ux_mode="atelier_rail", theme="obsidian_slate",
         inspiration="r/dataisbeautiful & Power BI Flow Stories", badge="Flow / Sankey",
         blurb="Traces learners from seven Open University modules directly into Distinction, Pass, Fail, or Withdrawn."),
    dict(id="g12", title="Module vs Outcome Cohort Matrix", dataset="oulad_cohorts", viz="heatmap",
         x="module", y="avg_score", color="final_result", size="", layer2="", ux_mode="kinetic_deck", theme="paper_studio",
         inspiration="Power BI Matrix Heatmap", badge="Matrix",
         blurb="Instant heatmap comparing mean assessment scores across every module and final outcome cell."),
    dict(id="g13", title="VLE Engagement vs Assessment Score", dataset="oulad_cohorts", viz="scatter",
         x="avg_vle_clicks", y="avg_score", color="final_result", size="students", layer2="", ux_mode="atelier_rail", theme="solarpunk_bento",
         inspiration="Tableau Public Education Analytics", badge="Correlation",
         blurb="Clear positive slope linking virtual learning clicks with Distinction and Pass scores."),
    dict(id="g14", title="Cohort Volume Across Presentations", dataset="oulad_cohorts", viz="small_multiples",
         x="semester", y="students", color="module", size="", layer2="", ux_mode="kinetic_deck", theme="phosphor_arcade",
         inspiration="Tableau Public Cohort Trellis", badge="Small Multiples",
         blurb="Small multiples tracking enrollment trajectory per module across four presentations."),

    dict(id="g15", title="US 50-State Renewables Hex Cartogram", dataset="us_climate_hex", viz="geo_hex",
         x="state_code", y="renewable_pct", color="census_region", size="", layer2="", ux_mode="atelier_rail", theme="solarpunk_bento",
         inspiration="NPR & r/dataisbeautiful US Hex Map", badge="US Hex Map",
         blurb="Every state gets equal visual footprint — Vermont, Washington, South Dakota, and Maine shine."),
    dict(id="g16", title="Retail Power Price vs Renewable Share", dataset="us_climate_hex", viz="scatter",
         x="renewable_pct", y="retail_cents_kwh", color="census_region", size="avg_mwh_per_capita", layer2="", ux_mode="kinetic_deck", theme="paper_studio",
         inspiration="r/dataisbeautiful Energy Economics", badge="Quadrant",
         blurb="Disproves simple myths: hydro/wind leaders span both the cheapest (WA, ID, SD) and pricier coastal grids."),
    dict(id="g17", title="Top States by Renewable Generation Share", dataset="us_climate_hex", viz="bar",
         x="state_name", y="renewable_pct", color="census_region", size="", layer2="retail_cents_kwh", ux_mode="atelier_rail", theme="obsidian_slate",
         inspiration="Tableau Public Ranked Bar + Layer 2", badge="Dual Layer",
         blurb="Ranked bars overlaid with a Layer 2 retail electricity price reference line."),

    dict(id="g18", title="Altitude vs Specialty Coffee Cupping Quality", dataset="coffee_flavor_supply", viz="scatter",
         x="elevation_m", y="cupping_score", color="belt", size="export_tons", layer2="", ux_mode="atelier_rail", theme="paper_studio",
         inspiration="Tableau Public Iron Viz Culinary Story", badge="Iron Viz Style",
         blurb="High-elevation washed and natural micro-lots command top cupping scores; Panama Geisha crowns the chart."),
    dict(id="g19", title="Coffee Export Volume by Belt & Lot", dataset="coffee_flavor_supply", viz="treemap",
         x="belt", y="export_tons", color="belt", size="export_tons", layer2="", ux_mode="kinetic_deck", theme="solarpunk_bento",
         inspiration="Tableau Public Trade Treemap", badge="Hierarchy",
         blurb="Brazil dominates export tonnage while East Africa and Central America lead on specialty score."),
    dict(id="g20", title="Green FOB Price Flow: Belt → Process Method", dataset="coffee_flavor_supply", viz="sankey",
         x="belt", y="export_tons", color="process", size="", layer2="", ux_mode="atelier_rail", theme="obsidian_slate",
         inspiration="r/dataisbeautiful Supply Chain Alluvial", badge="Flow",
         blurb="Shows how growing belts map onto Natural, Washed, Honey, and Wet-Hulled processing traditions."),

    dict(id="g21", title="2025 SaaS ARR Waterfall Bridge", dataset="saas_waterfall", viz="waterfall",
         x="driver", y="arr_delta_m", color="driver_type", size="", layer2="gross_margin_pct", ux_mode="atelier_rail", theme="paper_studio",
         inspiration="Power BI CFO Financial Bridge", badge="Financial Bridge",
         blurb="Cumulative ARR walk from Opening ARR through Enterprise, AI Upsell, and Churn with Layer 2 Margin."),
    dict(id="g22", title="Quarterly Net Expansion vs Margin Line", dataset="saas_waterfall", viz="dual_combo",
         x="quarter", y="arr_delta_m", color="driver_type", size="", layer2="gross_margin_pct", ux_mode="kinetic_deck", theme="obsidian_slate",
         inspiration="Power BI Executive KPI Combo", badge="Dual Layer",
         blurb="Tracks net ARR additions per quarter alongside climbing 71% → 81% software gross margin."),

    dict(id="g23", title="Metro Ridership Pulse: Line × Hour Heatmap", dataset="transit_rhythms", viz="heatmap",
         x="hour_slot", y="riders_k", color="transit_line", size="", layer2="", ux_mode="kinetic_deck", theme="phosphor_arcade",
         inspiration="r/dataisbeautiful Urban Transit Pulse", badge="Rhythm Matrix",
         blurb="Morning and evening rush waves light up across all five corridors while Airport Silver stays steady."),
    dict(id="g24", title="320-Field Telemetry Stress Deck (U5 Floor + Fever Dream Recovery)", dataset="wide_telemetry_320", viz="dual_combo",
         x="month", y="paid_amount", color="business_unit", size="", layer2="target_amount", ux_mode="kinetic_deck", theme="fever_dream",
         inspiration="DERPYBase U5 Floor + Top-Anchor Recovery Demo", badge="Wild Theme + 320 Fields",
         blurb="Opens the 320-field fixture in the wild Fever Dream theme — test Rescue Clean UX (Alt+Shift+R) without losing Layer 2!"),
]

# ---------------------------------------------------------------------------
# 4. Write all CSVs and Validate Dataset Row Contract
# ---------------------------------------------------------------------------

write_csv(ROWS_DIR / "viz_types.csv", list(VIZ_TYPES[0].keys()), VIZ_TYPES)
write_csv(ROWS_DIR / "ux_modes.csv", list(UX_MODES[0].keys()), UX_MODES)
write_csv(ROWS_DIR / "themes.csv", list(THEMES[0].keys()), THEMES)
write_csv(ROWS_DIR / "audio.csv", list(AUDIO_CUES[0].keys()), AUDIO_CUES)
write_csv(ROWS_DIR / "gallery.csv", list(GALLERY[0].keys()), GALLERY)

DATASET_COLS = [
    "dataset", "title", "category", "rows_count", "fields_count", "provenance",
    "license", "inspiration", "synthetic", "description",
    "default_viz", "default_x", "default_y", "default_color", "default_size", "default_layer2",
]
write_csv(ROWS_DIR / "datasets.csv", DATASET_COLS, DATASETS)
write_csv(ROWS_DIR / "fields.csv", ["dataset", "field", "kind", "label", "unit", "about"], FIELDS)

for ds_id, (cols, rows) in DATA_TABLES.items():
    write_csv(DATA_DIR / f"{ds_id}.csv", cols, rows)

# Validate contract integrity
ds_ids = {d["dataset"] for d in DATASETS}
viz_ids = {v["viz"] for v in VIZ_TYPES}
for f in FIELDS:
    assert f["dataset"] in ds_ids, f"Orphan field dataset {f['dataset']}"
    assert f["kind"] in VALID_KINDS, f"Bad kind {f['kind']}"
for g in GALLERY:
    assert g["dataset"] in ds_ids, f"Gallery {g['id']} bad dataset {g['dataset']}"
    assert g["viz"] in viz_ids, f"Gallery {g['id']} bad viz {g['viz']}"

# Compile offline bundle JS so standalone file:// opening works with zero CORS errors
bundle = {
    "datasets": DATASETS,
    "fields": FIELDS,
    "viz_types": VIZ_TYPES,
    "ux_modes": UX_MODES,
    "themes": THEMES,
    "gallery": GALLERY,
    "audio": AUDIO_CUES,
    "data": {ds_id: rows for ds_id, (_cols, rows) in DATA_TABLES.items()},
}
bundle_path = ROOT / "suite_bundle.js"
bundle_path.write_text(
    "// Auto-generated from rows/*.csv and data/*.csv by build_suite.py (do not hand-edit)\n"
    "window.DERPY_SUITE_BUNDLE = " + json.dumps(bundle, separators=(",", ":")) + ";\n",
    encoding="utf-8",
)

print(f"OK built suite-antigravity rows & bundle:")
print(f"  datasets: {len(DATASETS)}  fields: {len(FIELDS)}  viz_types: {len(VIZ_TYPES)}  gallery: {len(GALLERY)}")
print(f"  wide_telemetry_320 fields: {sum(1 for f in FIELDS if f['dataset']=='wide_telemetry_320')}")
print(f"  bundle size: {bundle_path.stat().st_size:,} bytes")
