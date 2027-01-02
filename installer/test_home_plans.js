// SPDX-License-Identifier: Apache-2.0
// CW-P2-7. Exercise the Home renderer without starting a server or opening a real intake plan.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, 'home', 'index.html'), 'utf8');
const escapeText = html.match(/^const esc = .*$/m)[0];
const render = html.match(/function renderSamples\(\) \{[\s\S]*?\n\}/)[0];
function plans(state) {
  const nodes = {'#samples': {}, '#plans': {}};
  vm.runInNewContext([escapeText, render, 'renderSamples()'].join('\n'), {
    S: {samples: [], plans: [], ...state}, $: key => nodes[key],
    document: {querySelectorAll: () => []}
  });
  return nodes['#plans'].innerHTML;
}
assert.match(plans({}), /None yet/);
const bad = {name: 'Old <plan>', error: 'Missing "column" & header'};
const warning = plans({plans_unreadable: [bad]});
assert.match(warning, /Old &lt;plan&gt;.*Missing &quot;column&quot; &amp; header/);
assert.doesNotMatch(warning, /None yet|data-plan=/);
const both = plans({plans: [{name: 'Orders'}], plans_unreadable: [bad]});
assert.match(both, /data-plan="Orders"/);
assert.ok(both.includes(warning));
