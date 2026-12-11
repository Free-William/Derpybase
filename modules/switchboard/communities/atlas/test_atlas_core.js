// SPDX-License-Identifier: Apache-2.0
// Node unit tests for Village Dispatch & Futures Atlas core (pure-JS SHA-256, SSE scoring, profile simulator, C15 packet).
const assert = require('assert');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

const CORE = require('./atlas_core.js');
const atlas = JSON.parse(fs.readFileSync(path.join(__dirname, 'atlas.json'), 'utf8'));

let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { pass++; }
  else { fail++; console.error('FAIL:', msg); }
}

// 1. Pure-JS SHA-256 matches Node crypto on empty, ASCII, Unicode, and both sealed forecast CSVs
for (const sample of ['', 'abc', 'DERPYBase · Seven Homes · ✦', 'a'.repeat(1000)]) {
  const expected = crypto.createHash('sha256').update(sample, 'utf8').digest('hex');
  ok(CORE.sha256(sample) === expected, `sha256 match for sample len=${sample.length}`);
}
for (const key of ['community', 'build']) {
  const s = atlas.seals[key];
  const jsHash = CORE.sha256(s.raw_csv);
  ok(jsHash === s.sha256_sealed && jsHash === s.sha256_actual, `${key} forecast CSV SHA-256 matches sealed digest`);
}

// 2. Probability tree scoring: Brier SSE, unknown preserved, unreachable children never scored as misses
const bf = atlas.atlas.build_forecasts;
const unscored = CORE.scoreTree(bf, [], {});
ok(unscored.summary.scored_groups === 0, 'unscored tree has 0 scored groups');
ok(unscored.summary.unknown_groups === 5, 'unscored build tree has 5 unknown groups');
ok(unscored.summary.mean_sse === null, 'mean_sse is null when all outcomes unknown');

// Simulate BF-01 happening (p=0.55) in G-DESIGN -> SSE = (0.55-1)^2 + 0.25^2 + 0.15^2 + 0.05^2 = 0.2900
const sim1 = CORE.scoreTree(bf, [], { 'G-DESIGN': 'BF-01' });
const gDesign = sim1.groups.find(g => g.group_id === 'G-DESIGN');
ok(Math.abs(gDesign.sse - 0.29) < 1e-4, `G-DESIGN SSE for BF-01 is 0.29 (got ${gDesign.sse})`);
ok(Math.abs(gDesign.uniform_sse - 0.75) < 1e-4, `G-DESIGN uniform baseline SSE is 0.75 (got ${gDesign.uniform_sse})`);

// Simulate BF-11 happening in G-WILL-T1 -> G-WILL-T2A (child of BF-10) MUST be marked unreachable, G-WILL-T2B stays reachable/unknown
const simBranch = CORE.scoreTree(bf, [], { 'G-WILL-T1': 'BF-11' });
const t2a = simBranch.groups.find(g => g.group_id === 'G-WILL-T2A');
const t2b = simBranch.groups.find(g => g.group_id === 'G-WILL-T2B');
ok(t2a.unreachable === true && t2a.sse === null, 'G-WILL-T2A marked unreachable when parent BF-10 did not happen');
ok(t2b.unreachable === false && t2b.winner === null, 'G-WILL-T2B stays reachable and unknown when parent BF-11 happened');
ok(simBranch.summary.unreachable_groups === 1, 'summary counts 1 unreachable group');

// 3. Hardware Profile Coverage Simulator (honest gaps & interpreting rules)
const bigSim = CORE.simulateProfile(atlas.canonical, 'big');
const mendBig = bigSim.find(x => x.home === 'mend');
const greenBig = bigSim.find(x => x.home === 'green');
const orchardBig = bigSim.find(x => x.home === 'orchard');
const hearthBig = bigSim.find(x => x.home === 'hearth');
ok(mendBig.mode === 'hearth-interpreted' && mendBig.member_count === 0 && mendBig.self_count === 0, 'Mend big profile: 0 members, 0 Self, Hearth interprets');
ok(greenBig.mode === 'hearth-interpreted' && /Hearth/.test(greenBig.speaker_label), 'Green big profile: open -> Hearth interprets with attribution');
ok(orchardBig.mode === 'candidate' && orchardBig.model === 'deepseek-r1:70b', 'Orchard big profile: candidate route only');
ok(hearthBig.mode === 'native-seen' && hearthBig.model === 'llama3.3:70b', 'Hearth big profile: native-seen llama3.3:70b');

const cloudSim = CORE.simulateProfile(atlas.canonical, 'one-cloud');
ok(cloudSim.every(x => x.mode === 'cloud-interpreted'), 'one-cloud profile marks all 7 homes cloud-interpreted');

// 4. C15 Grounded Packet Builder separates observed from proposed (coach-only)
const mendPkt = CORE.buildGroundedPacket(atlas, 'mend', 'big');
ok(mendPkt.members.length === 0 && /NONE \(0 members/.test(mendPkt.text), 'Mend packet honestly reports 0 members');
ok(mendPkt.promptArch.length === 0 && mendPkt.coachOnlyArch.length === 1 && mendPkt.coachOnlyArch[0].value === 'Druid', 'Mend proposed Druid stays in coach-only, excluded from prompt per C15');
ok(/Interpreted by Hearth from Patch's rows/.test(mendPkt.text), 'Mend packet includes interpreting.csv attribution footer');

const hearthPkt = CORE.buildGroundedPacket(atlas, 'hearth', 'big');
ok(hearthPkt.promptArch.length === 1 && hearthPkt.promptArch[0].status === 'observed', 'Hearth packet allows DH01 observed detail into prompt');
ok(hearthPkt.coachOnlyArch.length === 1 && hearthPkt.coachOnlyArch[0].value === 'Bard', 'Hearth proposed Bard stays coach-only per C15');

console.log(`atlas_core: ${pass} passed, ${fail} failed`);
process.exit(fail ? 1 : 0);
