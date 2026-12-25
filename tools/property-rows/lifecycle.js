// SPDX-License-Identifier: Apache-2.0
// Exercise the shipped Tasks handlers with deterministic host APIs.
'use strict';
const fs = require('node:fs'), vm = require('node:vm');
const src = fs.readFileSync(process.argv[2], 'utf8');
function handler(name) {
  const start = src.indexOf('function ' + name + '(');
  const end = src.indexOf('\n}', start);
  if (start < 0 || end < 0) throw Error('missing handler ' + name);
  return src.slice(start, end + 2);
}
const timers = new Map(), buttons = {}, messages = [];
let attempts = 0, ticks = 0;
const host = {
  S: {}, calm: () => false, render() {}, play() {},
  allRows: () => [1, 2, 3, 4].map(at => ({at})),
  setInterval(fn) { timers.set(1, fn); return 1; },
  clearInterval(id) { timers.delete(id); },
  pending: () => [], modal: (_, bind) => bind({}),
  $: id => buttons[id] ||= {}, Blob, URL: {createObjectURL: () => 'blob:test'},
  toast: (message, opts) => messages.push({message, bad: opts?.bad}),
  navigator: {clipboard: {writeText() { attempts++; return Promise.reject(Error('denied')); }}}
};
const api = vm.runInNewContext(handler('togglePlay') + '\n' + handler('exportRows') +
  '\n({togglePlay, exportRows})', host);
function tick() { for (const fn of timers.values()) { fn(); ticks++; } }
api.togglePlay();
tick();
const before = ticks;
api.togglePlay();
tick();
api.exportRows();
buttons['#cp'].onclick();
setImmediate(() => console.log(JSON.stringify({
  before, residual: ticks - before, handles: timers.size,
  denied: attempts === 1 && messages.length === 1 && messages[0].bad === true &&
    messages[0].message.includes('refused')
})));
