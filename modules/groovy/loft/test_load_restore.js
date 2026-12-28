// SPDX-License-Identifier: Apache-2.0
// Run with node test_load_restore.js. Reload the actual core in a fresh realm.
'use strict';
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const test = require('node:test');
const read = file => fs.readFileSync(__dirname + '/' + file, 'utf8');
const html = read('loft.html'), core = read('core.js');
const tables = name => JSON.parse(html.split('window.LOFT_' + name + '=')[1].split('\n')[0].trim().slice(0,-1));
const shipped = tables('ROWS'), build = tables('BUILD'), key = 'groovy-loft-1';
function studio(store = new Map(), events = {}){
  const window = {FEEL:{play(){}}, GROOVY_VOICES:{}, LOFT_ROWS:shipped, LOFT_BUILD:build, LOFT_COLS:tables('COLS')};
  const document = {readyState:'loading', addEventListener(type,fn){events[type]=fn;}, querySelector(){return null;}};
  const localStorage = {getItem:k => store.get(k) ?? null, setItem:(k,v) => store.set(k,v), removeItem:k => store.delete(k)};
  vm.runInNewContext(core.replace('if (document.readyState', 'restore(); if (document.readyState'),
    {window, document, localStorage, console, setTimeout, clearTimeout});
  return window.LOFT;
}
const clip = (l, id='c02') => l.find('clips',{clip:id});
const del = l => l.edit('remove', r => r.clips.splice(0,1));
test('standalone includes this core', () => assert.ok(html.includes(core.trim())));
test('loaded base persists before edits, after edits and after reset', () => {
  const s = new Map(), l = studio(s), base = structuredClone(shipped);
  base.clips.find(c => c.clip==='c02').mute='1';
  assert.ok(l.load(base));
  assert.equal(clip(studio(s)).mute,'1');
  del(l);
  const again = studio(s);
  assert.equal(clip(again).mute,'1');
  assert.equal(clip(again,'c01'),undefined);
  again.reset();
  assert.equal(clip(studio(s)).mute,'0');
});
test('undo restores CSV and event order, redo remains exportable separately', () => {
  const s = new Map(), l = studio(s), csv = l.toCSV('clips');
  del(l); l.undo();
  assert.equal(l.toCSV('clips'),csv);
  assert.equal(studio(s).toCSV('clips'),csv);
  assert.ok(!l.editsCSV().includes('remove'));
  assert.match(l.editsCSV(true),/redo,1,.*remove/);
  studio(s).redo();
  assert.equal(clip(studio(s),'c01'),undefined);
});
test('reject bad heads, damaged base and invalid redo without partial replay', () => {
  const s = new Map(), l = studio(s);
  del(l); del(l); l.undo();
  const raw = s.get(key);
  for (const mutate of [
    ...[-1,99,1.5,null,undefined,'1',true].map(h => o => o.head=h),
    o => o.groups[1].ops[0].b.mute='1',
    o => o.groups[1].ops[0].a=123,
    o => o.groups[1].ops[0].a={...o.groups[1].ops[0].b,clip:'c99'},
    o => o.groups[1].ops[0].b=null,
    o => o.base={...shipped,rules:[]},
    o => o.base={...shipped,clips:[...shipped.clips,shipped.clips[0]]}
  ]){
    const o=JSON.parse(raw); mutate(o); const bad=JSON.stringify(o); s.set(key,bad);
    const fresh=studio(s);
    assert.equal(fresh.history.head,0);
    assert.ok(clip(fresh,'c01'));
    assert.equal(s.get(key+'-refused'),bad);
    assert.ok(!s.has(key));
  }
  for (const bad of ['null','false','0','""','{','']){
    s.set(key,bad); studio(s); assert.ok(!s.has(key));
  }
});
test('a gesture cannot straddle undo, redo, edit or reset', () => {
  for (const action of ['undo','redo','edit','reset']){
    const l = studio(); del(l); if (action==='redo') l.undo();
    l.begin(); clip(l).mute='1';
    if (action==='edit') l.edit('other',r => r.clips.splice(-1)); else l[action]();
    assert.equal(l.commit('late'),false);
    assert.equal(clip(l).mute,'0');
    assert.equal(Boolean(clip(l,'c01')),action==='undo'||action==='reset');
  }
});
test('failed write cannot resurrect an older song', () => {
  const s=new Map(), l=studio(s); del(l);
  s.set=()=>{throw Error('quota');};
  l.reset(); assert.ok(!s.has(key)); assert.ok(clip(studio(s),'c01'));
});
test('reload after each guided build step', () => {
  const s=new Map(); let l=studio(s);
  assert.ok(l.load(build.bare)); assert.equal(studio(s).R.rules.length,0);
  for (const ops of [build.kit,...build.steps.map(step=>step.ops)]){
    assert.ok(l.propose(ops,'build').ok);
    const prior = l;
    l = studio(s);
    assert.equal(l.history.head,prior.history.head);
    assert.equal(JSON.stringify(l.R),JSON.stringify(prior.R));
  }
  assert.equal(studio(s).history.head,18);
});
test('active pointer keeps its temporary clip until release', () => {
  const events={}, l=studio(new Map(),events);
  del(l);
  events.pointerdown({pointerId:7}); l.begin();
  l.R.clips.push({...shipped.clips[0],clip:'copy'});
  l.undo(); l.redo(); l.reset();
  assert.equal(l.edit('loop',()=>assert.fail('mixed gestures')),false);
  assert.equal(l.history.head,1);
  assert.ok(clip(l,'copy'));
  events.pointerup({pointerId:7});
  assert.ok(l.commit('copy'));
  l.undo(); assert.ok(!clip(l,'copy'));
  assert.equal(l.history.head,1);
});
test('legacy history still replays from the shipped song', () => {
  const s=new Map(), l=studio(s); del(l);
  const saved=JSON.parse(s.get(key)); delete saved.groups[0].order;
  s.set(key, JSON.stringify(saved));
  const fresh=studio(s); assert.equal(fresh.history.head,1);
  assert.ok(!clip(fresh,'c01')); fresh.undo(); assert.ok(clip(fresh,'c01'));
});
test('deleting and undoing each clip preserves the original note ordering', () => {
  const l = studio(), csv = l.toCSV('clips');
  const notes = () => JSON.stringify(Array.from({length:512},(_,i)=>l.notesAt(i)));
  const original = notes();
  for (const c of shipped.clips){
    assert.ok(l.edit('delete',r => r.clips.splice(r.clips.findIndex(x=>x.clip===c.clip),1)));
    l.undo();
    assert.equal(l.toCSV('clips'),csv);
    assert.equal(notes(),original);
  }
});
test('uninterrupted build reopens all groups', () => {
  const s = new Map(), l = studio(s);
  assert.ok(l.load(build.bare));
  for (const ops of [build.kit, ...build.steps.map(step => step.ops)]) {
    assert.ok(l.propose(ops, 'build').ok);
  }
  const reopened = studio(s);
  assert.equal(reopened.history.head, 18);
  assert.equal(JSON.stringify(reopened.R), JSON.stringify(l.R));
});
