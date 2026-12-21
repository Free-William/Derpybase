// The demo PC, walked in a phone-sized browser: pair, glance, approve with a PIN, talk, Stop. No PC, no postbox.
//   node modules/pocket/e2e-demo.mjs [--shots DIR]
import { createRequire } from 'node:module'; import { spawn } from 'node:child_process';
import path from 'node:path'; import { fileURLToPath } from 'node:url'; import { mkdirSync } from 'node:fs';
const here = path.dirname(fileURLToPath(import.meta.url));
const si = process.argv.indexOf('--shots'), shots = si > 0 ? path.resolve(process.argv[si + 1]) : null; if (shots) mkdirSync(shots, { recursive: true });
const require = createRequire(import.meta.url); let pw; try { pw = require('playwright'); } catch { pw = require('/opt/node22/lib/node_modules/playwright'); }
const srv = spawn('python3', ['-m','http.server','8893','--bind','127.0.0.1','--directory',path.join(here, 'app')]);
await new Promise(r=>setTimeout(r,800));
const b = await pw.chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args:['--no-sandbox'] });
const p = await (await b.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:2, isMobile:true, hasTouch:true })).newPage();
const errs=[]; p.on('pageerror',e=>errs.push(e.message)); p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
async function pin(d){ for(const x of d) await p.click(`#sheet .pad button[aria-label="${x}"]`); await p.click('#sheet .pad button[aria-label="Done"]'); }
await p.goto('http://127.0.0.1:8893/?demo');
await p.waitForSelector('#sheet:not([hidden])'); await pin('1357'); await pin('1357');
await p.waitForFunction(()=>document.querySelector('#sheet').hidden,null,{timeout:20000});
await p.waitForSelector('.stats .big',{timeout:20000});
if (shots) await p.screenshot({ path: path.join(shots, 'd1-demo-glance.png') });
await p.click('#dock button:has-text("Needs you")'); await p.waitForSelector('button[data-verb=approve]');
await p.click('button[data-verb=approve] >> nth=0'); await pin('1357');
await p.waitForFunction(()=>/Approving|Done/.test(document.querySelector('.toast').textContent),null,{timeout:20000});
if (shots) await p.screenshot({ path: path.join(shots, 'd2-demo-approved.png') });
await p.click('#dock button:has-text("Talk")'); await p.waitForSelector('.msg',{timeout:20000});
await p.fill('textarea','Can someone check plot B?'); await p.click('button[data-verb=say]');
await p.waitForFunction(()=>/Got it/.test(document.querySelector('#panel').textContent),null,{timeout:20000});
if (shots) await p.screenshot({ path: path.join(shots, 'd3-demo-talk.png') });
await p.click('#dock button:has-text("Door")'); await p.waitForSelector('button[data-verb=stop]'); await p.click('button[data-verb=stop]');
await p.waitForSelector('button[data-verb="door-resume"]',{timeout:20000});
if (shots) await p.screenshot({ path: path.join(shots, 'd4-demo-door.png') });
await b.close(); srv.kill();
console.log(errs.length ? '✗ script errors: ' + errs.join(' | ') : '✓ the demo PC pairs, answers, approves, talks and stops, with no script errors');
process.exit(errs.length ? 1 : 0);
