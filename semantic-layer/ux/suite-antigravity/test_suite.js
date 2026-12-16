#!/usr/bin/env node
// SPDX-License-Identifier: Apache-2.0
// Automated verification suite for DERPYBase C-suite (semantic-layer/ux/suite-antigravity/)
"use strict";

const assert = require("assert");
const fs = require("fs");
const path = require("path");

const ROOT = __dirname;
const suite = require(path.join(ROOT, "suite.js"));

let passed = 0;
function test(name, fn) {
  try {
    fn();
    passed++;
    console.log(`  PASS  ${name}`);
  } catch (err) {
    console.error(`  FAIL  ${name}\n        ${err.message}`);
    process.exitCode = 1;
  }
}

function readCsv(rel) {
  return suite.parseCSV(fs.readFileSync(path.join(ROOT, rel), "utf-8"));
}

console.log("=== DERPYBase C-suite (Antigravity) Automated Checks ===");

const datasets = readCsv("rows/datasets.csv");
const fields = readCsv("rows/fields.csv");
const vizTypes = readCsv("rows/viz_types.csv");
const uxModes = readCsv("rows/ux_modes.csv");
const themes = readCsv("rows/themes.csv");
const gallery = readCsv("rows/gallery.csv");
const audio = readCsv("rows/audio.csv");

test("1. Dataset Row Contract headers & valid field kinds", () => {
  const fieldsRawHead = fs.readFileSync(path.join(ROOT, "rows/fields.csv"), "utf-8").split(/\r?\n/)[0].trim();
  assert.strictEqual(fieldsRawHead, "dataset,field,kind,label,unit,about");
  const validKinds = new Set(["dim", "measure", "time", "geo", "parent", "label"]);
  assert.ok(datasets.length >= 8, `Expected >=8 datasets, got ${datasets.length}`);
  for (const f of fields) {
    assert.ok(validKinds.has(f.kind), `Invalid field kind ${f.kind} on ${f.dataset}.${f.field}`);
    assert.ok(f.label.length > 0, `Empty label on ${f.dataset}.${f.field}`);
  }
  for (const d of datasets) {
    const dataPath = path.join(ROOT, "data", `${d.dataset}.csv`);
    assert.ok(fs.existsSync(dataPath), `Missing data file ${dataPath}`);
    const rows = readCsv(path.join("data", `${d.dataset}.csv`));
    assert.strictEqual(String(rows.length), d.rows_count, `Row count mismatch on ${d.dataset}`);
    const dsFields = fields.filter((f) => f.dataset === d.dataset);
    assert.strictEqual(String(dsFields.length), d.fields_count, `Field count mismatch on ${d.dataset}`);
    const cols = new Set(Object.keys(rows[0] || {}));
    for (const f of dsFields) {
      assert.ok(cols.has(f.field), `Missing column ${f.field} in data/${d.dataset}.csv`);
    }
  }
});

test("2. Scale fixture (wide_telemetry_320) has 300+ fields across 2+ layers", () => {
  const wide = fields.filter((f) => f.dataset === "wide_telemetry_320");
  assert.ok(wide.length >= 300, `Expected >=300 fields, got ${wide.length}`);
  const layers = new Set(wide.map((f) => f.about.split("·")[0].trim()));
  assert.ok(layers.size >= 6, `Expected >=6 semantic layers, got ${layers.size}`);
});

test("3. Compatibility engine matches fitting charts purely from field kinds", () => {
  const treeFields = fields.filter((f) => f.dataset === "tree_of_life");
  const treeRes = suite.computeFittingViz(treeFields, vizTypes);
  const treeFitIds = new Set(treeRes.fitting.map((v) => v.viz));
  assert.ok(treeFitIds.has("treemap") && treeFitIds.has("sunburst"), "Tree of Life must fit treemap & sunburst");
  assert.ok(!treeFitIds.has("geo_hex") && !treeFitIds.has("line"), "Tree of Life must NOT fit geo_hex or line");

  const usFields = fields.filter((f) => f.dataset === "us_climate_hex");
  const usFitIds = new Set(suite.computeFittingViz(usFields, vizTypes).fitting.map((v) => v.viz));
  assert.ok(usFitIds.has("geo_hex") && usFitIds.has("scatter"), "US Atlas must fit geo_hex & scatter");
  assert.ok(!usFitIds.has("treemap") && !usFitIds.has("slopegraph"), "US Atlas must NOT fit treemap or slopegraph");

  // Sparse synthetic dataset (1 dim + 1 measure only)
  const sparse = [
    { dataset: "s", field: "cat", kind: "dim", label: "Cat", unit: "", about: "" },
    { dataset: "s", field: "val", kind: "measure", label: "Val", unit: "", about: "" },
  ];
  const sparseIds = new Set(suite.computeFittingViz(sparse, vizTypes).fitting.map((v) => v.viz));
  assert.deepStrictEqual([...sparseIds].sort(), ["bar", "lollipop", "waterfall"]);
});

test("4. Switching datasets clears stale bindings & filters while preserving UX/theme", () => {
  const catalog = { datasets, fields, viz_types: vizTypes };
  const before = {
    dataset: "world_energy",
    viz: "dual_combo",
    bindings: { x: "year", y: "generation_twh", color: "source", size: "carbon_intensity", layer2: "clean_share_pct" },
    filters: { region: ["Europe"] },
    uxMode: "kinetic_deck",
    theme: "phosphor_arcade",
  };
  const after = suite.switchDatasetState(before, "tree_of_life", catalog);
  assert.strictEqual(after.dataset, "tree_of_life");
  assert.strictEqual(after.uxMode, "kinetic_deck");
  assert.strictEqual(after.theme, "phosphor_arcade");
  assert.deepStrictEqual(after.filters, {}, "Stale filters must be cleared");
  const treeFieldNames = new Set(fields.filter((f) => f.dataset === "tree_of_life").map((f) => f.field));
  for (const [slot, fname] of Object.entries(after.bindings)) {
    if (fname) assert.ok(treeFieldNames.has(fname), `Stale binding ${fname} survived in slot ${slot}`);
  }
});

test("5. Wild theme recovery preserves dataset, viz, filters, and Layer 2", () => {
  const wild = {
    dataset: "wide_telemetry_320",
    viz: "dual_combo",
    bindings: { x: "month", y: "paid_amount", color: "business_unit", size: "", layer2: "target_amount" },
    filters: { business_unit: ["Cloud Core"] },
    agg: "avg",
    sortDir: "asc",
    uxMode: "kinetic_deck",
    theme: "fever_dream",
    reducedMotion: true,
  };
  const rescued = suite.rescueThemeState(wild);
  assert.strictEqual(rescued.theme, "paper_studio");
  assert.strictEqual(rescued.uxMode, "atelier_rail");
  assert.strictEqual(rescued.dataset, "wide_telemetry_320");
  assert.strictEqual(rescued.viz, "dual_combo");
  assert.strictEqual(rescued.bindings.layer2, "target_amount", "Layer 2 must survive recovery");
  assert.deepStrictEqual(rescued.filters, { business_unit: ["Cloud Core"] }, "Filters must survive recovery");
  assert.strictEqual(rescued.agg, "avg");
});

test("6. Drop validation refuses invalid kind bindings with reason + 1-click fix", () => {
  const dim = { field: "region", kind: "dim", label: "Region" };
  const meas = { field: "generation_twh", kind: "measure", label: "Generation" };
  const geo = { field: "state_code", kind: "geo", label: "State Code" };

  const r1 = suite.validateDrop(dim, "layer2", "dual_combo");
  assert.strictEqual(r1.ok, false);
  assert.strictEqual(r1.fixSlot, "color");

  const r2 = suite.validateDrop(dim, "y", "bar");
  assert.strictEqual(r2.ok, false);
  assert.strictEqual(r2.fixSlot, "x");

  const r3 = suite.validateDrop(dim, "x", "geo_hex");
  assert.strictEqual(r3.ok, false);

  assert.strictEqual(suite.validateDrop(meas, "layer2", "dual_combo").ok, true);
  assert.strictEqual(suite.validateDrop(geo, "x", "geo_hex").ok, true);
});

test("7. Paired UX modes, 24 gallery cards, audio cues, and WCAG contrast >= 4.5:1", () => {
  assert.strictEqual(uxModes.length, 2, "Must provide 2 heavily varied UX choices");
  assert.ok(gallery.length >= 20, `Gallery must be rich (>=20 cards), got ${gallery.length}`);
  assert.ok(audio.length >= 6, "Audio cues must be defined in rows/audio.csv");

  const dsSet = new Set(datasets.map((d) => d.dataset));
  const vzSet = new Set(vizTypes.map((v) => v.viz));
  for (const g of gallery) {
    assert.ok(dsSet.has(g.dataset), `Gallery ${g.id} references unknown dataset ${g.dataset}`);
    assert.ok(vzSet.has(g.viz), `Gallery ${g.id} references unknown viz ${g.viz}`);
  }

  for (const t of themes) {
    const ratio = suite.contrastRatio(t.ink, t.surface);
    assert.ok(ratio >= 4.5, `Theme ${t.theme} failed WCAG AA contrast (${ratio.toFixed(2)}:1)`);
  }
  const safeRatio = suite.contrastRatio("#f8fafc", "#0f172a");
  assert.ok(safeRatio >= 15.0, `Top anchor contrast must exceed AAA (${safeRatio.toFixed(2)}:1)`);
});

console.log(`\nSummary: ${passed}/7 test groups passed.`);
