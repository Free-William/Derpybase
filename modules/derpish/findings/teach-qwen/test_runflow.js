// Execute the template's script with only the DOM operations the chart uses.
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const script = fs.readFileSync(__dirname + '/runflow.html', 'utf8').split('<script>')[1].split('</script>')[0];
function element() {
  return {
    children: [], dataset: new Proxy({}, {set: (obj, key, value) => Reflect.set(obj, key, String(value))}), classList: {add() {}, toggle() {}},
    append(...items) { this.children.push(...items); },
    appendChild(item) { this.append(item); },
    addEventListener(name, handler) { this[name] = handler; },
    querySelectorAll(selector) {
      return this.children.filter(c => c.className?.split(' ').includes(selector.slice(1)));
    },
    querySelector(selector) { return this.querySelectorAll(selector)[0]; }
  };
}
for (const [head, chart, expected, ids = ['a'], selected] of require('./rows/runflow-cases.json')) {
  const nodes = {};
  const get = key => nodes[key] ??= element();
  const document = {createElement: element, querySelector: get, getElementById: get};
  const data = {cols:['id'], key:'id', rows:ids.map(id => ({id})), charts:[
    {head, ...chart},
    {head:'control', steps:[{kind:'end', name:'answer'}], passes:Object.fromEntries(ids.map(id => [id, {answer:'yes'}]))}
  ]};
  vm.runInNewContext(script.replace('{{data}}', () => JSON.stringify(data)), {document});
  assert.deepEqual(nodes.figs.children.map(d => String(d.children[0].textContent)), [expected, ids.length ? String(ids.length) : 'Unavailable'], head);
  ids.forEach((id, i) => {
    nodes['#t tbody'].children[i].click();
    const value = index => nodes.c.children[index].querySelector('.box').querySelector('.val').textContent;
    assert.equal(value(1), 'yes', head);
    if (selected) assert.equal(value(0), selected[i], head);
    if (chart.steps?.[0]?.kind === 'start') assert.equal(value(0), 'row ' + id, head);
  });
}
