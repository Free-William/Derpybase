// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
//
// Bring your own AI: the Dashboard's ask box can send your words to a model you choose (one on your own computer, or a
// cloud model with your own key) instead of the built-in rules. The choices are rows (byom/providers.csv), what a
// reply may contain is rows (byom/contract.csv), and what refuses a reply is rows (byom/gates.csv). The system prompt
// is built from the contract rows and the field list. A model never touches the page: it proposes a plan, the gates
// pass or hold each tile, and the passing tiles go through the same agentSteps() the rules use. Nothing but your ask
// and the fields' names and meanings is sent: no data rows.
(function(){
'use strict';
const R = window.BYOM_ROWS || {providers: [], contract: [], gates: []};
const PROV = R.providers.slice().sort((a, b) => +a.order - +b.order);
const byId = id => PROV.find(p => p.id === id);
const GATE = Object.fromEntries(R.gates.map(g => [g.gate, g]));
const CHOICE_ALIAS = R.choice_aliases || [], TITLE_CLAIMS = R.title_claims || [];
const LS = 'derpybase.ai', KS = 'derpybase.ai.key';
const usable = p => p && p.status === 'ready';
// Studio's FIELDS and FB are top-level let/const in the main script: shared by name, not on window
const fields = () => (typeof FIELDS !== 'undefined' ? FIELDS : window.FIELDS) || [];
const field = id => { const m = (typeof FB !== 'undefined' ? FB : window.FB) || {}; return Object.prototype.hasOwnProperty.call(m, id) ? m[id] : undefined; };
// what the model is told: the usable fields of your project set (the field list's "N of M"), so a small local model's
// context isn't filled with a whole layer it wasn't asked about
const sent = () => fields().filter(f => (f.role !== 'measure' || okMeasure(f)) && (!window.PICKER || PICKER.shows(f.id)));
const avoids = () => ((typeof PAIRS !== 'undefined' ? PAIRS : window.PAIRS) || []).filter(x => x.kind === 'avoid_with');

// ---------------------------------------------------------------- settings: provider, address and model in localStorage;
// the key in sessionStorage (gone when the tab closes) unless you tick "remember on this computer"
function cfg(){
  let c = {}; try { c = JSON.parse(localStorage.getItem(LS) || '{}'); } catch (e) { c = {}; }
  const p = byId(c.provider);
  if (!usable(p)) c = {provider: 'rules'};
  const q = byId(c.provider);
  return {provider: q.id, base_url: c.base_url != null ? c.base_url : q.base_url, model: c.model != null ? c.model : q.model, remember: !!c.remember,
          key: (c.remember ? localStorage.getItem(KS) : sessionStorage.getItem(KS)) || ''};
}
function save(c){
  localStorage.setItem(LS, JSON.stringify({provider: c.provider, base_url: c.base_url, model: c.model, remember: !!c.remember}));
  localStorage.removeItem(KS); sessionStorage.removeItem(KS);
  if (c.key) (c.remember ? localStorage : sessionStorage).setItem(KS, c.key);
  paint();
}

// ---------------------------------------------------------------- the prompt, from the contract rows and the field list
const range = s => { const m = /^(\d+)\.\.(\d+)$/.exec(s || ''); return m ? [+m[1], +m[2]] : null; };
const okMeasure = f => !['deprecated', 'not_built'].includes(f.status);
function prompt(){
  const line = r => `- ${r.key} (${r.type}${r.allowed ? ': ' + r.allowed : ''}${r.limit ? ', ' + r.limit : ''}${r.required === 'yes' ? ', required' : ''}): ${r.about}`;
  const F = sent();
  const dim = F.find(f => f.role === 'dimension'), mea = F.find(f => f.role === 'measure');
  const ex = {title: 'Cost by payer', tiles: [{title: (mea ? mea.name : 'Measure') + ' by ' + (dim ? dim.name : 'dimension'), rows: dim ? [dim.id] : [], vals: mea ? [mea.id] : [], viz: 'bars', why: 'One sentence a person can check.'}]};
  return ['You plan dashboards for DERPYBase Studio, a semantic layer. Reply with ONE JSON object and nothing else.',
    'Plan keys:', ...R.contract.filter(r => r.level === 'plan').map(line),
    'Each tile has these keys:', ...R.contract.filter(r => r.level === 'tile').map(line),
    'Rules: rows (categories) and vals (measures) are lists of field ids in quotes, like "rows": ["<dimension id>"], "vals": ["<measure id>"], never positions or numbers. A field id is the text before the first " | " in the list below, copied exactly. Use only those ids and never invent one. Prefer approved fields. If the ask cannot be met with these fields, return no tiles and say why in refusals. Do not guess numbers: Studio computes them.',
    'Never group a number by a field the dictionary says to avoid it with:', ...avoids().map(x => `- ${x.from} by ${x.to}: ${x.reason}`),
    'Fields (id | role | name | grain | approval | meaning):',
    ...F.map(f => [f.id, f.role, f.name, f.grain || '', f.approval || '', (f.meaning || '').slice(0, 160)].join(' | ')),
    'Example reply: ' + JSON.stringify(ex)].join('\n');
}

// ---------------------------------------------------------------- a small model inside this tab (WebLLM on WebGPU)
// The address is the WebLLM module, the model one of byom/browser_models.csv. Loading never holds up an ask: the first
// ask starts the download and falls back (Savant, then the rules) until the model is ready; it is cached after that.
const BM = R.browser_models || [];
// has(): the browser speaks WebGPU; adapter(): it also hands out a graphics adapter (some say yes to the first and
// then give null, which WebLLM would only discover deep in its load)
const GPU = {has: () => !!navigator.gpu, adapter: async () => !navigator.gpu.requestAdapter || !!(await navigator.gpu.requestAdapter())};
const ENG = {key: '', promise: null, engine: null, pct: 0, error: ''};
// import() runs code in Studio's origin, where keys sit, so it loads only a module URL a webllm row in providers.csv
// names, version pinned in the URL (AG-P0-9a). An edited or stored address is refused, never imported. (import() takes
// no integrity option, so SRI isn't possible here; the pin and the exact-match allowlist are the guard.)
const pinnedModuleUrl = raw => {
  const s = String(raw || '');
  if (!s || /\s/.test(s)) return false;
  try {
    const u = new URL(s);
    return u.protocol === 'https:' && !u.username && !u.password && !u.search && !u.hash
      && !u.pathname.split('/').includes('..') && /@\d+\.\d+\.\d+$/.test(u.pathname);
  } catch (e) { return false; }
};
const MODULES = PROV.filter(p => p.api === 'webllm' && pinnedModuleUrl(p.base_url)).map(p => p.base_url);
function load(c){
  const key = c.base_url + ' ' + c.model;
  if (!MODULES.includes(c.base_url)) throw new Error('Studio loads the in-browser model only from the pinned module address in providers.csv (' + (MODULES.join(', ') || 'none') + '), not from ' + JSON.stringify(String(c.base_url || '').slice(0, 80)));
  if (ENG.key === key && (ENG.engine || ENG.promise)) return ENG;
  if (!GPU.has()) throw new Error("This browser has no WebGPU, so it can't run a model in the tab. Chrome or Edge, Safari 26, or Firefox on Windows can");
  Object.assign(ENG, {key, engine: null, pct: 0, error: ''});
  ENG.promise = GPU.adapter()
    .then(ok => { if (!ok) throw new Error("This browser has WebGPU but gave no graphics adapter, so it can't run a model in the tab"); return import(/* webpackIgnore: true */ c.base_url); })
    .then(m => m.CreateMLCEngine(c.model, {initProgressCallback: r => { ENG.pct = Math.round((r.progress || 0) * 100); paint(); }}))
    .then(e => { if (ENG.key === key){ ENG.engine = e; ENG.pct = 100; paint(); window.toast && toast(short(byId(c.provider), c) + ' is ready in this browser'); } return e; })
    .catch(e => { if (ENG.key === key){ ENG.error = e.message || String(e); ENG.promise = null; paint(); } throw e; });
  ENG.promise.catch(() => {});
  return ENG;
}
async function inTab(c, system, user, signal, wait, meta){
  const E = load(c), stopped = () => new Promise((_, no) => signal.addEventListener('abort', () => no(new Error('stopped')), {once: true}));
  if (!E.engine){
    if (!wait) throw new Error(`it's still downloading its model (${E.pct}%). It keeps going in the background, and the next ask uses it once it's ready`);
    await Promise.race([E.promise, stopped()]);
  }
  if (signal.aborted) throw new Error('stopped');
  // Esc or the time limit stops the model itself, not only the wait: WebLLM keeps the GPU busy until it is interrupted
  const halt = () => { try { E.engine.interruptGenerate && E.engine.interruptGenerate(); } catch (e) {} };
  signal.addEventListener('abort', halt, {once: true});
  try {
    const p = byId(c.provider), cap = +p.max_tokens || 1200;
    const r = await Promise.race([E.engine.chat.completions.create({messages: [{role: 'system', content: system}, {role: 'user', content: user}], temperature: 0, max_tokens: cap, extra_body: {enable_thinking: false}}), stopped()]);
    const ch = (r.choices || [])[0] || {};
    Object.assign(meta, {finish: ch.finish_reason || '', tokens: ((r.usage || {}).completion_tokens) || 0, cap});
    return (ch.message || {}).content;
  } finally { signal.removeEventListener('abort', halt); }
}

// ---------------------------------------------------------------- one call, OpenAI-compatible or Anthropic
// What each provider row says about the call (providers.csv): max_tokens, the cap sent; cap_param, the name the API
// takes it under; thinking_off, how that API turns a model's thinking off (a plan is one JSON object: thinking only
// spends the cap); no_temperature, the models that refuse a temperature. A blank thinking_off means the API has no
// switch for it, or its models don't think.
const THINK_OFF = {chat_template_kwargs: b => { b.chat_template_kwargs = {enable_thinking: false}; }, reasoning_effort: b => { b.reasoning_effort = 'none'; }};
// why a reply ended, the same words for every API: length means it was cut off at the cap
const CUT = {length: 'length', max_tokens: 'length'};
async function call(c, system, user, signal, wait, meta){
  meta = meta || {};
  const p = byId(c.provider), base = (c.base_url || '').replace(/\/+$/, '');
  // your own AI chat, by copy and paste (relay/relay.js): the page never calls it, the visitor carries the question over
  if (p.api === 'relay'){
    if (!window.RELAY) throw new Error('the relay is not on this page');
    return RELAY.ask({task: 'studio-ask', system, user, signal, title: 'Ask your own AI to plan this',
      accept: t => { const o = parse(t); return o && typeof o === 'object' && (Array.isArray(o.tiles) || o.ok === true) ? {ok: true} : {ok: false}; }});
  }
  if (!base) throw new Error('No address set for ' + p.name);
  const cap = +p.max_tokens || 1200;
  let t;
  if (p.api === 'webllm') t = await inTab(c, system, user, signal, wait, meta);
  else {
    let res;
    if (p.api === 'anthropic'){
      res = await fetch(base + '/messages', {method: 'POST', signal, headers: {'content-type': 'application/json', 'x-api-key': c.key, 'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true'},
        body: JSON.stringify({model: c.model, max_tokens: cap, temperature: 0, system, messages: [{role: 'user', content: user}]})});
    } else {
      const h = {'content-type': 'application/json'}; if (c.key) h.authorization = 'Bearer ' + c.key;
      const body = {messages: [{role: 'system', content: system}, {role: 'user', content: user}]}; if (c.model) body.model = c.model;
      if (!(p.no_temperature && new RegExp(p.no_temperature, 'i').test(c.model || ''))) body.temperature = 0;
      body[p.cap_param || 'max_tokens'] = cap;
      if (THINK_OFF[p.thinking_off]) THINK_OFF[p.thinking_off](body);
      res = await fetch(base + '/chat/completions', {method: 'POST', signal, headers: h, body: JSON.stringify(body)});
    }
    const j = await res.json().catch(() => null);
    if (!res.ok) throw new Error((j && j.error && (j.error.message || j.error)) || ('HTTP ' + res.status));
    const ch = p.api === 'anthropic' ? null : ((j.choices || [])[0] || {}), u = j.usage || {};
    t = p.api === 'anthropic' ? ((j.content || []).find(b => b.type === 'text') || {}).text : (ch.message || {}).content;
    Object.assign(meta, {finish: (p.api === 'anthropic' ? j.stop_reason : ch.finish_reason) || '', tokens: u.completion_tokens || u.output_tokens || 0, cap});
  }
  meta.cut = CUT[meta.finish] === 'length';
  // cut off with nothing to show: say so, rather than "no text" or "not a plan" (audit3 CW-P0-1)
  if (meta.cut && !stripThink(t || '').trim()) throw new Error(cutOff(meta) + ' before it wrote an answer (thinking, or a long preamble, used up the cap)');
  if (typeof t !== 'string') throw new Error('The reply had no text');
  return t;
}
const cutOff = m => `it was cut off after ${m.tokens || m.cap} tokens`;
// a model's thinking is not its answer: drop whole <think> blocks, everything before a closing tag whose opening tag
// was in the prompt (Qwen3's template), and an unclosed block to the end (the reply was cut off mid-thought)
function stripThink(text){
  let s = String(text).replace(/<think>[\s\S]*?<\/think>/gi, '');
  const close = s.search(/<\/think>/i); if (close >= 0) s = s.slice(close + 8);
  const open = s.search(/<think>/i); if (open >= 0) s = s.slice(0, open);
  return s;
}
function parse(text){
  text = stripThink(text);
  const s = String(text).replace(/```(?:json)?/gi, ''), a = s.indexOf('{'), b = s.lastIndexOf('}');
  if (a < 0 || b < a) return null;
  const tryJson = raw => { try { return JSON.parse(raw); } catch (e) { try { return JSON.parse(raw.replace(/,\s*([}\]])/g, '$1')); } catch (e2) { return null; } } };
  const direct = tryJson(s.slice(a, b + 1));
  if (direct) return direct;
  // prose around the JSON sometimes contains stray braces like "{payer}": scan balanced objects and prefer one with tiles
  let first = null;
  for (let i = a; i <= b; i++){
    if (s[i] !== '{') continue;
    let depth = 0, str = false, escCh = false;
    for (let j = i; j <= b; j++){
      const ch = s[j];
      if (str){ if (escCh) escCh = false; else if (ch === '\\') escCh = true; else if (ch === '"') str = false; continue; }
      if (ch === '"') str = true;
      else if (ch === '{') depth++;
      else if (ch === '}' && --depth === 0){
        const cand = tryJson(s.slice(i, j + 1));
        if (cand && typeof cand === 'object' && !Array.isArray(cand)){
          if (Array.isArray(cand.tiles)) return cand;
          if (!first) first = cand;
        }
        break;
      }
    }
  }
  return first;
}

// ---------------------------------------------------------------- the gates, read from the contract rows
function check(obj){
  const held = [], moved = [], hold = (gate, what, tile) => held.push({gate, tile, say: `${what} ${GATE[gate] ? GATE[gate].say : ''}`.trim()});
  const P = R.contract.filter(r => r.level === 'plan'), T = R.contract.filter(r => r.level === 'tile');
  if (!obj || typeof obj !== 'object' || Array.isArray(obj) || !Array.isArray(obj.tiles)){ hold('shape', 'The reply'); return {plan: null, held}; }
  const plan = {title: String(obj.title || 'your ask').slice(0, 90), tiles: [], refusals: []};
  const tl = range((P.find(r => r.key === 'tiles') || {}).limit) || [0, 6];
  if (obj.tiles.length > tl[1]) hold('size', `${obj.tiles.length} tiles`);
  const rf = P.find(r => r.key === 'refusals');
  if (Array.isArray(obj.refusals)) plan.refusals = obj.refusals.slice(0, (range(rf && rf.limit) || [0, 6])[1]).map(x => String(x).slice(0, 300)).filter(Boolean);
  if (obj.tiles.length === 0 && !plan.refusals.length){ hold('shape', 'An empty plan with no refusals'); return {plan: null, held}; }
  obj.tiles.slice(0, tl[1]).forEach((t0, i) => {
    let t = t0;
    const name = `Tile ${i + 1}` + (t && t.title ? ` (“${String(t.title).slice(0, 60)}”)` : ''), before = held.length, out = {};
    if (!t || typeof t !== 'object'){ hold('shape', name); return; }
    // shelf aliases (categories/measures from contract.csv) normalize into rows/vals; a measure in rows or dimension in vals moves to its own shelf
    const shelfRows = T.filter(r => r.type === 'fields');
    const shelf = Object.fromEntries(shelfRows.map(r => [r.key, r.allowed.split('|')]));
    const keys = Object.keys(shelf), arr = k => (Array.isArray(t[k]) ? t[k] : t[k] != null && t[k] !== '' ? [t[k]] : []).map(String);
    const lists = Object.fromEntries(keys.map(k => [k, arr(k)]));
    for (const r of shelfRows) for (const al of (r.aliases || '').split('|').filter(Boolean)){
      const extra = arr(al);
      if (extra.length){ for (const id of extra) if (!lists[r.key].includes(id)) lists[r.key].push(id); moved.push(`${name}: read ${al} as the ${r.key === 'vals' ? 'measures' : 'categories'} shelf`); }
    }
    for (const k of keys) for (const id of lists[k].slice()){
      const f = field(id), home = f && keys.find(o => o !== k && shelf[o].includes(f.role) && !shelf[k].includes(f.role));
      if (home){ lists[k] = lists[k].filter(x => x !== id); if (!lists[home].includes(id)) lists[home].push(id); moved.push(`${name}: moved ${f.name} to ${home === 'vals' ? 'the numbers' : 'the categories'}, where a ${f.role} goes`); }
    }
    t = Object.assign({}, t, lists);
    for (const r of T){
      const v = t[r.key], lim = range(r.limit), has = v != null && v !== '' && !(Array.isArray(v) && !v.length);
      if (!has){ if (r.required === 'yes') hold(r.type === 'fields' ? 'size' : 'reason', `${name}: ${r.key} is missing, so it`); continue; }
      if (r.type === 'text') out[r.key] = String(v).slice(0, +r.limit || 240);
      else if (r.type === 'choice'){
        // a plain synonym (bar for bars) is read as what it means (byom/choice_aliases.csv), and the log says so
        const said = String(v).trim().toLowerCase(), al = CHOICE_ALIAS.find(x => x.key === r.key && x.said === said), w = al ? al.means : said;
        if (r.allowed.split('|').includes(w)){ out[r.key] = w; if (w !== v) moved.push(`${name}: read ${r.key} “${v}” as “${w}”`); }
        else hold('choice', `${name}: ${r.key} “${v}”`);
      }
      else if (r.type === 'number'){ const n = Math.round(+v); if (lim && n >= lim[0] && n <= lim[1]) out[r.key] = n; else hold('size', `${name}: ${r.key} ${v}`); }
      else if (r.type === 'fields'){
        const ids = (Array.isArray(v) ? v : [v]).map(String), ok = [];
        if (lim && (ids.length < lim[0] || ids.length > lim[1])) hold('size', `${name}: ${ids.length} ${r.key}`);
        for (const id of ids){
          const f = field(id);
          if (!f) hold('reach', `${name}: “${id}”`);
          else if (!r.allowed.split('|').includes(f.role)) hold('role', `${name}: ${f.name} (${f.role})`);
          else if (f.role === 'measure' && !okMeasure(f)) hold('built', `${name}: ${f.name}`);
          else if (!ok.includes(id)) ok.push(id);
        }
        out[r.key] = ok;
      }
    }
    // a title must not promise what the tile won't show (byom/title_claims.csv): a missing setting takes the title's
    // promise (checked against the contract's own limit/allowed values); a setting that contradicts it is held
    for (const c of TITLE_CLAIMS){
      const m = new RegExp(c.pattern, 'i').exec(out.title || ''); if (!m) continue;
      const want = c.value.replace(/\$(\d)/g, (_, n) => m[+n]), row = T.find(r => r.key === c.key) || {}, typed = row.type === 'number' ? +want : want;
      if (out[c.key] == null){
        const lim = range(row.limit);
        if (row.type === 'number' && lim && !(typed >= lim[0] && typed <= lim[1])){ hold('size', `${name}: the title says “${m[0]}” (${c.key} ${typed})`); }
        else if (row.type === 'choice' && row.allowed && !row.allowed.split('|').includes(String(typed))){ hold('choice', `${name}: the title says “${m[0]}” (${c.key} “${typed}”)`); }
        else { out[c.key] = typed; moved.push(`${name}: the title says “${m[0]}”, so ${c.key} is ${typed}`); }
      }
      else if (String(out[c.key]) !== String(typed)) hold('claims', `${name}: the title says “${m[0]}” but ${c.key} is ${out[c.key]}, so it`);
    }
    if (out.topN && !(out.rows && out.rows.length)) hold('claims', `${name}: topN (${out.topN}) needs at least one category in rows, so it`);
    for (const x of avoids()) if ((out.vals || []).includes(x.from) && (out.rows || []).includes(x.to)) hold('pairs', `${name}: ${field(x.from).name} by ${field(x.to).name} (${x.reason})`);
    if (held.length === before) plan.tiles.push(Object.assign({rows: []}, out));
  });
  plan.moved = moved;
  return {plan, held};
}

// ---------------------------------------------------------------- ask: model first, then the next ready fallback, then the rules
let ctl = null;
// how long each attempt may take, in ms: the AI you chose, then each fallback (recorders and checks may shorten them)
const LIMITS = {chosen: 90000, fallback: 15000};
const NOT_CHAT = (R.not_chat || []).map(r => r.pattern.toLowerCase());
const chatty = id => !NOT_CHAT.some(x => String(id).toLowerCase().includes(x));
// the chat models a local server has: GET /models, embedding and other non-chat models left out (byom/not_chat.csv)
async function installed(c, signal){
  const p = byId(c.provider); if (p.api === 'webllm') return BM.map(m => m.model);
  if (p.kind !== 'local' && p.kind !== 'builtin') return [];
  try { const r = await fetch((c.base_url || '').replace(/\/+$/, '') + '/models', {signal}); const j = await r.json(); return (j.data || []).map(m => m.id).filter(chatty); } catch (e) { return []; }
}
const closest = (want, have) => { const w = String(want || '').split(':')[0]; return have.find(h => h === want) || have.find(h => h.split(':')[0] === w) || have.find(h => w && h.startsWith(w)) || have[0]; };
const short = (p, c) => p.name.replace(/ \(.*/, '') + (c.model ? ' (' + c.model + ')' : '');
const MODEL_ERR = /not found|no such model|does not exist|model_not_found|model is required|missing.*model/i;
// one try with one provider: a plan (maybe with held tiles) or a reason it failed
async function attempt(c0, text, limit){
  let c = c0;
  if (byId(c.provider).api === 'relay' && window.RELAY) limit = RELAY.limit('studio-ask');   // a person is carrying it: minutes, not seconds
  // each attempt has its own clock; Esc (the whole ask's controller) still stops every attempt
  const p = byId(c.provider), ac = new AbortController(), user = () => ac.abort('user'), timer = setTimeout(() => ac.abort('time'), limit);
  if (ctl.signal.aborted) user(); else ctl.signal.addEventListener('abort', user);
  try {
    let t0 = performance.now(), reply, swap = '';
    if (!c.model && (p.kind === 'local' || p.kind === 'builtin')){
      const loaded = closest('', await installed(c, ac.signal));
      if (loaded){ swap = `No model was set, so Studio used ${loaded} from /models`; c = Object.assign({}, c, {model: loaded}); t0 = performance.now(); }
    }
    const meta = {};
    try { reply = await call(c, prompt(), text, ac.signal, false, meta); if (p.api === 'relay'){ const s = RELAY.sites.find(x => x.id === RELAY.prefs().site); if (s) c = Object.assign({}, c, {model: s.name}); } }
    catch (e){
      if (e && e.stopped) return {aborted: true};
      // the model name isn't installed or was required (Ollama reads "llama3.2" as "llama3.2:latest"): use the closest chat model it has
      if (!MODEL_ERR.test(e.message || '')) throw e;
      const pick = closest(c.model, await installed(c, ac.signal));
      if (!pick || pick === c.model) throw e;
      swap = `${c.model || 'The default model'} isn't installed, so Studio used ${pick}, the closest one that is`; c = Object.assign({}, c, {model: pick}); t0 = performance.now();
      reply = await call(c, prompt(), text, ac.signal, false, meta);
    }
    const ms = Math.round(performance.now() - t0), {plan, held} = check(parse(reply));
    if (!plan) return {why: meta.cut ? `${short(p, c)}'s reply was cut off after ${meta.tokens || meta.cap} tokens, so it wasn't a whole plan` : `${short(p, c)}'s reply wasn't a plan Studio can read`, held};
    if (swap) plan.moved = [swap, ...(plan.moved || [])];
    return {plan, held, ms, reply, who: short(p, c)};
  } catch (e){
    if (ac.signal.aborted && ac.signal.reason !== 'time') return {aborted: true};
    return {why: `${short(p, c)} didn't answer: ` + (ac.signal.aborted ? `it took longer than ${limit / 1000} s` : (e instanceof TypeError ? 'the browser could not reach it' + (p.origin_note ? ' (' + p.origin_note + ')' : '') : e.message))};
  } finally { clearTimeout(timer); ctl.signal.removeEventListener('abort', user); }
}
// the chosen model first; if it fails, the next ready fallback row that speaks a model API (Savant on this computer);
// then the built-in rules, which always answer
async function ask(text){
  const c = cfg(), p = byId(c.provider);
  if (p.api === 'rules') return null;
  ctl = new AbortController(); busy(p);
  try {
    let r = await attempt(c, text, LIMITS.chosen); const misses = [];
    if (r.aborted) return r;
    if (!r.plan){
      misses.push(r.why);
      for (const f of PROV.filter(x => x.kind === 'builtin' && x.id !== p.id && usable(x) && x.api !== 'rules')){
        busy(f); const fr = await attempt({provider: f.id, base_url: f.base_url, model: f.model, key: ''}, text, LIMITS.fallback);
        if (fr.aborted) return fr;
        if (fr.plan){ r = fr; r.via = f; break; }
        misses.push(fr.why);
      }
    }
    if (!r.plan){ fx('refuse'); return {fallback: misses.join('. ') + '. The built-in rules planned this instead.', held: r.held}; }
    const {plan, held} = r;
    plan.planner = r.via ? `Planned by ${r.who}, the small fallback model on this computer, because ${misses.join('; ')}. Every tile it proposed went through the gates, and Studio computes every number.`
                         : `Planned by ${r.who}, the AI you chose, from your words and the field list. Every tile it proposed went through the gates, and Studio computes every number.`;
    plan.preface = [`${r.who} answered in ${(r.ms / 1000).toFixed(1)} s: ${plan.tiles.length} tile${plan.tiles.length === 1 ? '' : 's'} passed the gates${held.length ? ', ' + held.length + ' held' : ''}.`];
    plan.preface.push(...(plan.moved || []).map(m => m.charAt(0).toUpperCase() + m.slice(1) + '.'));
    plan.refusals = [...plan.refusals, ...held.map(h => `Held by the ${h.gate} gate: ${h.say}.`)];
    fx(held.length ? 'refuse' : 'done');
    return r;
  } finally { ctl = null; busy(null); }
}

// ---------------------------------------------------------------- hook: the ask box keeps working exactly as before when the rules are chosen
function hook(){
  if (typeof window.runAgent !== 'function' || window.runAgent.byom) return;
  const orig = window.runAgent;
  const wrapped = async function(text, replay){
    if (replay || ctl || (typeof AG !== 'undefined' && AG.running) || byId(cfg().provider).api === 'rules') return orig(text, replay);
    const r = await ask(text || 'cost and utilization overview');
    if (!r || r.aborted) return r && r.aborted ? undefined : orig(text, replay);
    // The Flows and Hybrids wrappers underneath call agentPlan themselves, so the model's plan stands in for the rules
    // for the whole of this one build, and the rules come back when it ends.
    const rules = window.agentPlan;
    window.agentPlan = function(a){
      if (r.plan) return Object.assign({}, r.plan);
      const p = rules(a); p.preface = [r.fallback, ...(p.preface || [])]; return p;
    };
    BYOM.last = r;
    try { return await orig(text, replay); } finally { window.agentPlan = rules; }
  };
  wrapped.byom = true; window.runAgent = wrapped; ORIG = orig;
}
// a plan from outside the ask box (the visitor's own AI through a Studio link, relay/link.js): the same gates, then the
// same visible build as the rules, so the visitor watches every step. Returns what was built and what was held.
let ORIG = null;
async function build(raw, text, who){
  const {plan, held} = check(raw);
  const out = {built: [], held: held.map(h => ({gate: h.gate, why: h.say}))};
  if (!plan){ out.why = "That wasn't a plan Studio can read: one JSON object with a title and a tiles list"; fx('refuse'); return out; }
  while ((typeof AG !== 'undefined' && AG.running) || ctl) await new Promise(r => setTimeout(r, 200));
  plan.planner = `Planned by ${who}, from your words and the field list. Every tile it proposed went through the gates, and Studio computes every number.`;
  plan.preface = [`${who} sent ${plan.tiles.length + held.length} tile${plan.tiles.length + held.length === 1 ? '' : 's'}: ${plan.tiles.length} passed the gates${held.length ? ', ' + held.length + ' held' : ''}.`, ...(plan.moved || []).map(m => m.charAt(0).toUpperCase() + m.slice(1) + '.')];
  plan.refusals = [...plan.refusals, ...held.map(h => `Held by the ${h.gate} gate: ${h.say}.`)];
  const before = (typeof state !== 'undefined' ? state.dash : []).slice(), rules = window.agentPlan;
  window.agentPlan = () => Object.assign({}, plan);
  try { await (ORIG || window.runAgent)(text || plan.title); } finally { window.agentPlan = rules }   // put the rules planner back after a linked plan
  out.built = state.dash.filter(t => !before.includes(t)).map(t => t.title);
  fx(held.length ? 'refuse' : 'done');
  return out;
}

// ---------------------------------------------------------------- the picker by the ask box
const $ = s => document.querySelector(s), esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, ch => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[ch]);
const fx = n => { try { window.FEEL && FEEL.play(n); } catch (e) {} };
const KIND = {builtin: 'Built in', relay: 'Your own AI chat (copy and paste: no key, nothing to install)', browser: 'In this browser (free, private, one download)', site: 'On this website', local: 'On this computer (free, private)', cloud: 'Cloud, with your own key', custom: 'Anything else'};
function busy(p){
  const b = $('#askbtn'); if (!b) return;
  if (p){ b.dataset.label = b.dataset.label || b.textContent; b.textContent = p.api === 'relay' ? 'Waiting for your AI… (Esc stops)' : `Asking ${p.name.replace(/ \(.*/, '')}… (Esc stops)`; b.classList.add('byom-busy'); }
  else { if (b.dataset.label) b.textContent = b.dataset.label; b.classList.remove('byom-busy'); }
}
function paint(){
  const w = $('#aiwho'); if (!w) return;
  const c = cfg(), p = byId(c.provider);
  const off = $('#relayoffer'); if (off) off.hidden = p.id !== 'rules';
  w.dataset.kind = p.kind; w.querySelector('.who').textContent = p.id === 'rules' ? 'Built-in rules' : p.name.replace(/ \(.*/, '') + (c.model ? ' · ' + c.model : '');
  w.title = 'Which AI plans your dashboards: ' + p.name;
  if (p.api === 'webllm' && ENG.key === c.base_url + ' ' + c.model && !ENG.engine){
    w.querySelector('.who').textContent += ENG.error ? ' · failed to load' : ' · ' + ENG.pct + '%';
    if (ENG.error) w.title += '. It failed to load: ' + ENG.error;
  }
}
function ui(){
  const ask = $('#askbtn'); if (!ask || $('#aiwho')) return;
  ask.insertAdjacentHTML('afterend', '<button class="btn byom-who" id="aiwho" aria-haspopup="dialog" aria-expanded="false"><span class="dot" aria-hidden="true"></span><span class="who"></span> ▾</button>');
  document.body.insertAdjacentHTML('beforeend', '<div id="aipop" class="byom-pop" role="dialog" aria-label="Your AI" hidden></div>');
  if (window.RELAY && RELAY.offered() && byId('relay')){
    $('#aiwho').insertAdjacentHTML('afterend', `<button type="button" class="btn byom-offer" id="relayoffer" title="${esc(byId('relay').about)}">✨ Use your own AI <small>ChatGPT, Claude, Gemini…</small></button>`);
    $('#relayoffer').onclick = () => { save(Object.assign(cfg(), {provider: 'relay', base_url: '', model: ''})); fx('done'); window.toast && toast('Your own AI plans the next ask. Type what you want to see and press Ask.'); const q = $('#askq'); q && q.focus(); };
  }
  window.LINK && LINK.offer();   // relay/link.js: on a site that serves /link, the visitor's AI can drive this page
  $('#aiwho').onclick = e => { e.stopPropagation(); $('#aipop').hidden ? open() : close(); };
  document.addEventListener('keydown', e => { if (e.key !== 'Escape') return; if (ctl){ ctl.abort('user'); fx('close'); } else if (!$('#aipop').hidden) close(true); });
  document.addEventListener('pointerdown', e => { const pop = $('#aipop'); if (!pop.hidden && !pop.contains(e.target) && e.target.id !== 'aiwho') close(); });
  paint();
}
function form(c){
  const p = byId(c.provider), opts = Object.entries(KIND).map(([k, label]) => {
    const ps = PROV.filter(x => x.kind === k); if (!ps.length) return '';
    return `<optgroup label="${esc(label)}">` + ps.map(x => `<option value="${x.id}" ${x.id === p.id ? 'selected' : ''} ${usable(x) ? '' : 'disabled'}>${esc(x.name)}${usable(x) ? '' : ' (coming)'}</option>`).join('') + '</optgroup>';
  }).join('');
  const net = p.api !== 'rules' && p.api !== 'savant' && p.api !== 'relay';
  return `<h4>Which AI plans your dashboards?</h4>
    <label>AI <select id="ai_p">${opts}</select></label>
    <p class="about">${esc(p.about)}${/^https?:\/\//i.test(String(p.get_it || '').trim()) ? ` <a href="${esc(String(p.get_it).trim())}" target="_blank" rel="noopener">Get it</a>` : ''}</p>
    ${p.api === 'relay' && window.RELAY ? relayForm() : ''}
    ${net ? `<label>Address <input id="ai_u" value="${esc(c.base_url)}" placeholder="http://localhost:11434/v1" spellcheck="false"></label>
    <label>Model <input id="ai_m" list="ai_ml" value="${esc(c.model)}" placeholder="${p.kind === 'local' ? 'empty: the one loaded' : 'model name'}" spellcheck="false"><datalist id="ai_ml"></datalist></label>
    ${p.key !== 'no' ? `<label>Key <input id="ai_k" type="password" value="${esc(c.key)}" placeholder="${p.key === 'maybe' ? 'if your server needs one' : 'your own API key'}" autocomplete="off"></label>
    <label class="chk"><input type="checkbox" id="ai_r" ${c.remember ? 'checked' : ''}> Remember the key on this computer (otherwise it's forgotten when this tab closes)</label>` : ''}
    ${p.origin_note ? `<p class="note">${esc(p.origin_note)}</p>` : ''}
    ${p.kind === 'browser' ? `<p class="sent"><b>Nothing leaves the page:</b> the model runs in this tab. The first use downloads it from Hugging Face (${esc(sizeOf(c.model))}) and the browser keeps it.${GPU.has() ? '' : ' <b>This browser has no WebGPU</b>, so Studio will use its fallbacks.'}</p>` : `<p class="sent"><b>What is sent:</b> your words and the names and meanings of the ${sent().length} fields in your project set, to ${esc((c.base_url || '').replace(/^https?:\/\//, '').split('/')[0] || 'the address above')} only. No data rows. The gates check every tile it proposes, and Studio computes every number.</p>`}` : `<p class="sent">Nothing leaves the page.</p>`}
    <div class="row"><span id="ai_s" role="status" aria-live="polite"></span>${net ? '<button class="btn" id="ai_t">Test</button>' : ''}<button class="btn tiger" id="ai_ok">Done</button></div>
    <p class="more"><a href="https://github.com/Free-William/Derpybase/blob/master/docs/32-bring-your-own-ai.md" target="_blank" rel="noopener">How to set up each one</a></p>`;
}
// the relay's own choices: which look, and which AI it opens first (relay/looks.csv, relay/sites.csv)
function relayForm(){
  const rp = RELAY.prefs();
  return `<fieldset class="byom-looks"><legend>How it looks</legend>` + RELAY.looks.map(l => `<label class="chk"><input type="radio" name="ai_look" value="${esc(l.id)}" ${rp.look === l.id ? 'checked' : ''}> <span><b>${esc(l.name)}</b>: ${esc(l.about)}</span></label>`).join('') + `</fieldset>
    <p class="sent"><b>Nothing is sent by this page.</b> When you ask, Studio copies a question for you (your words and the names and meanings of the ${sent().length} fields in your project set, no data rows) and opens your AI in a new tab. You paste its answer back, and the gates check every tile before anything is built.</p>`;
}
function sizeOf(model){ const m = BM.find(x => x.model === model); return m && m.download_mb ? 'about ' + (m.download_mb >= 1000 ? (m.download_mb / 1000).toFixed(1) + ' GB' : m.download_mb + ' MB') : 'size not measured yet'; }
function read(){
  const v = id => { const el = $('#' + id); return el ? (el.type === 'checkbox' ? el.checked : el.value.trim()) : undefined; };
  const c = cfg(); return {provider: v('ai_p'), base_url: v('ai_u') ?? c.base_url, model: v('ai_m') ?? c.model, key: v('ai_k') ?? '', remember: v('ai_r') ?? false};
}
function open(){
  const pop = $('#aipop'), btn = $('#aiwho');
  const draw = c => {
    pop.innerHTML = form(c);
    $('#ai_p').onchange = e => { const p = byId(e.target.value); draw({provider: p.id, base_url: p.base_url, model: p.model, key: '', remember: false}); fx('toggle'); };
    $('#ai_ok').onclick = () => { const lk = document.querySelector('input[name=ai_look]:checked'); if (lk && window.RELAY) RELAY.setPrefs({look: lk.value}); save(read()); close(true); fx('done'); const c = cfg(), p = byId(c.provider); window.toast && toast('Dashboards are planned by ' + p.name + (p.api === 'webllm' ? ': downloading the model now' : ''));
      if (p.api === 'webllm') try { load(c); } catch (e) { window.toast && toast(e.message); } };
    const t = $('#ai_t'); if (t) t.onclick = () => test(read());
    const dl = $('#ai_ml'); if (dl) installed(c).then(ms => { dl.innerHTML = ms.map(m => `<option value="${esc(m)}">`).join(''); BYOM.models = ms; const mi = $('#ai_m'); if (mi && !mi.value && ms.length) mi.placeholder = `empty: ${ms[0]} (from /models)`; });
  };
  draw(cfg()); pop.hidden = false; btn.setAttribute('aria-expanded', 'true');
  const r = btn.getBoundingClientRect(); pop.style.top = (r.bottom + 6) + 'px'; pop.style.left = Math.max(8, Math.min(innerWidth - pop.offsetWidth - 8, r.right - pop.offsetWidth)) + 'px';
  $('#ai_p').focus(); fx('open');
}
function close(focus){ const pop = $('#aipop'); if (!pop || pop.hidden) return; pop.hidden = true; $('#aiwho').setAttribute('aria-expanded', 'false'); if (focus) $('#aiwho').focus(); }
async function test(c){
  const s = $('#ai_s'), p = byId(c.provider); s.className = 'wait'; s.textContent = 'Asking…';
  const t0 = performance.now(), ac = new AbortController(), tm = setTimeout(() => ac.abort(), 30000);
  try {
    let use = c;
    if (!use.model && (p.kind === 'local' || p.kind === 'builtin')){ const ms = await installed(use, ac.signal); if (ms.length) use = Object.assign({}, use, {model: ms[0]}); }
    if (p.api === 'webllm'){ clearTimeout(tm); s.textContent = 'Downloading the model into this browser (first time only)…'; }
    const out = parse(await call(use, 'Reply with the JSON object {"ok": true} and nothing else.', 'ping', ac.signal, true));
    const ms = Math.round(performance.now() - t0);
    s.className = 'good'; s.textContent = `✓ Answered${!c.model && use.model ? ' with ' + use.model : ''} in ${(ms / 1000).toFixed(1)} s` + (out && out.ok === true ? '' : ' (but not as JSON: plans may be held)'); fx('done');
  } catch (e){
    const have = MODEL_ERR.test(e.message || '') ? await installed(c) : [];
    if (have.length){ s.className = 'bad'; s.textContent = `✗ ${c.model || 'That model'} isn't installed. This server has: ${have.slice(0, 6).join(', ')}. Pick one in Model.`; fx('refuse'); return; }
    s.className = 'bad'; s.textContent = '✗ ' + (e instanceof TypeError ? 'Couldn\'t reach it. ' + (p.origin_note || 'Is it running, and does it allow this page?') : e.message); fx('refuse');
  } finally { clearTimeout(tm); }
}

const BYOM = window.BYOM = {limits: LIMITS, rows: R, providers: PROV, gpu: GPU, engine: ENG, load, cfg, save, prompt, call, parse, stripThink, check, ask, hook, build, last: null};
hook(); ui();
})();
