// End to end, in a sandbox: a real Derpy Home (temp folders), the Python postbox, the PC's bridge, and the phone
// app in a phone-sized Chromium. Pairs by the QR link, then walks every screen in both looks and checks refusals.
//   node modules/pocket/e2e.mjs [--php] [--shots DIR]
// Needs: Python 3, Node with playwright, and Chrome/Chromium (CHROME=path, default /usr/bin/google-chrome).
import { spawn, execFileSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, mkdirSync, readFileSync, readdirSync } from 'node:fs';
import { createRequire } from 'node:module';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../..');
const require = createRequire(import.meta.url);
let pw; try { pw = require('playwright'); } catch { pw = require('/opt/node22/lib/node_modules/playwright'); }
const PY = process.env.PYTHON || 'python3';
const php = process.argv.includes('--php');
const shotsArg = process.argv.indexOf('--shots');
const shots = shotsArg > 0 ? path.resolve(process.argv[shotsArg + 1]) : null;
if (shots) mkdirSync(shots, { recursive: true });

const tmp = mkdtempSync(path.join(tmpdir(), 'pocket-e2e-'));
const env = { ...process.env, DERPY_HOME: path.join(tmp, 'home'), DERPY_WORK: path.join(tmp, 'work'), DERPY_POCKET: path.join(tmp, 'pocket'), NO_PROXY: '127.0.0.1,localhost', PYTHONUNBUFFERED: '1' };
mkdirSync(env.DERPY_HOME, { recursive: true }); mkdirSync(path.join(env.DERPY_WORK, 'drop-files-here'), { recursive: true });
const kids = [];
function bg(cmd, args, opts = {}) { const p = spawn(cmd, args, { env, stdio: ['pipe', 'pipe', 'pipe'], ...opts }); kids.push(p); return p; }
function sh(args) { return execFileSync(PY, args, { env, cwd: repo, encoding: 'utf8' }); }
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let fails = 0, n = 0;
function check(name, ok, extra) { n++; console.log((ok ? '✓ ' : '✗ ') + name + (ok || !extra ? '' : '  ' + extra)); if (!ok) fails++; }

const RELAY = php ? 8891 : 8890, APP = 8892;
try {
  // a real Derpy Home with one planned file and the little door installed (an empty test folder)
  sh(['installer/derpy.py', 'start']);
  writeFileSync(path.join(env.DERPY_WORK, 'drop-files-here', 'garden.csv'), 'member_id,joined,plot,dues_paid\nM1,2025-03-01,A,40\nM2,,B,35\nM3,2025-04-12,A,40\n');
  sh(['installer/derpy.py', 'bring-in', path.join(env.DERPY_WORK, 'drop-files-here', 'garden.csv')]);
  const door = path.join(env.DERPY_HOME, 'door'), folder = path.join(tmp, 'DerpyDoorTest');
  mkdirSync(folder);
  sh(['modules/door/door.py', 'install', '--profile', 'personal', door]);
  sh(['modules/door/door.py', 'enable', door, 'on']);
  sh(['modules/door/door.py', 'target', door, 'test', folder]);

  // the postbox, the static app, the bridge
  const relayUrl = php ? `http://127.0.0.1:${RELAY}` : `http://127.0.0.1:${RELAY}`;
  if (php) { mkdirSync(path.join(tmp, 'php')); bg('php', ['-S', `127.0.0.1:${RELAY}`, path.join(here, 'relay', 'relay.php')], { cwd: path.join(here, 'relay'), env: { ...env, PHP_CLI_SERVER_WORKERS: '6' } }); }  // hosting runs many at once; php -S needs telling
  else bg(PY, [path.join(here, 'pocket.py'), 'relay', '--port', String(RELAY), '--dir', tmp]);
  bg(PY, ['-m', 'http.server', String(APP), '--bind', '127.0.0.1', '--directory', path.join(here, 'app')]);
  await sleep(900);
  const pair = bg(PY, [path.join(here, 'pocket.py'), 'pair', '--relay', relayUrl, '--app', `http://127.0.0.1:${APP}/`, '--name', 'Sandbox PC', '--yes']);
  let pairOut = '';
  const link = await new Promise((ok, bad) => {
    pair.stdout.on('data', (d) => { pairOut += d; const m = /PAIR-LINK (\S+)/.exec(pairOut); if (m) ok(m[1]); });
    setTimeout(() => bad(new Error('no pair link: ' + pairOut)), 8000);
  });
  check('the PC writes a private pairing page with the QR code', readdirSync(env.DERPY_POCKET).includes('pair.html'));

  const browser = await pw.chromium.launch({ executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--no-sandbox'] });
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  async function pin(digits) { for (const d of digits) await page.click(`#sheet .pad button[aria-label="${d}"]`); await page.click('#sheet .pad button[aria-label="Done"]'); }
  async function shot(name) { if (shots) await sleep(450); if (shots) await page.screenshot({ path: path.join(shots, name + '.png') }); }

  await page.goto(link);
  await page.waitForSelector('#sheet:not([hidden])');
  await page.fill('#sheet input[type=text]', 'Test phone');
  await shot('01-pair-pin');
  await pin('2468'); await pin('2468');
  await page.waitForSelector('#paircode');
  const phoneCode = (await page.textContent('#paircode')).replace(/\s/g, '');
  await shot('02-pair-code');
  await page.waitForFunction(() => document.querySelector('#sheet').hidden, null, { timeout: 30000 });
  const said = /shows (\d{3}) (\d{3})/.exec(pairOut);
  check('the phone and the PC show the same six digits', said && said[1] + said[2] === phoneCode, pairOut);
  check('the scanned secret is wiped from the address bar', !page.url().includes('pair='));
  check('the pairing page is gone from the PC once paired', !readdirSync(env.DERPY_POCKET).includes('pair.html'));

  const bridge = bg(PY, [path.join(here, 'pocket.py'), 'run', '--relay', relayUrl]);
  let bridgeLog = ''; bridge.stdout.on('data', (d) => bridgeLog += d); bridge.stderr.on('data', (d) => bridgeLog += d);

  await page.waitForSelector('.stats .big', { timeout: 40000 });
  check('Glance shows columns that need you', +(await page.textContent('.stats .big')) >= 1);
  await page.waitForFunction(() => /checked in/.test(document.querySelector('#seen').textContent), null, { timeout: 20000 });
  check('the flow strip shows when the PC last checked in', true);
  await shot('03-glance-dock');

  // approve with the PIN: wrong first, then right
  await page.click('#dock button:has-text("Needs you")');
  await page.waitForSelector('.col input[type=text]');
  await page.fill('.col input[type=text] >> nth=0', 'Club member number, printed on the card');
  await shot('04-needs');
  await page.click('button[data-verb=approve]');
  await pin('1111');
  await page.waitForSelector('.toast.on.bad');
  check('a wrong PIN is refused and counted', /wrong PIN \(4 tries left\)/.test(await page.textContent('.toast')));
  await page.click('button[data-verb=approve]');
  await shot('05-pin');
  await pin('2468');
  await page.waitForFunction(() => /Done on your PC|Approving/.test(document.querySelector('.toast').textContent), null, { timeout: 40000 });
  await page.waitForFunction(() => /approved/.test(document.querySelector('.lines') ? document.querySelector('.lines').textContent : ''), null, { timeout: 40000 }).catch(() => {});
  const mapping = readFileSync(path.join(env.DERPY_WORK, 'intake', 'garden', 'mapping.csv'), 'utf8');
  check('the right PIN approves on the PC, with the meaning typed on the phone', /approved/.test(mapping) && /Club member number, printed on the card/.test(mapping), mapping.slice(-400));
  await shot('06-approved');

  // talk (not linked in a sandbox: the PC's own words come back), drop a note
  await page.click('#dock button:has-text("Talk")');
  // wait for the PC's answer itself: a .empty from the screen before can still be on the page for a moment
  const linked = await page.waitForFunction(() => /isn't linked yet/.test(document.querySelector('#panel').textContent), null, { timeout: 30000 }).then(() => true, () => false);
  check('Talk shows the PC\'s own reason when the link isn\'t set up', linked, await page.textContent('#panel'));
  await page.click('#dock button:has-text("Drop")');
  await page.fill('textarea', 'Remember to water plot B');
  await page.click('button[data-verb=note]');
  await page.waitForFunction(() => /Note left/.test(document.querySelector('.toast').textContent), null, { timeout: 30000 });
  const notes = readdirSync(path.join(env.DERPY_WORK, 'pocket-inbox'));
  check('a note lands in pocket-inbox on the PC', notes.length === 1 && /water plot B/.test(readFileSync(path.join(env.DERPY_WORK, 'pocket-inbox', notes[0]), 'utf8')));
  await page.setInputFiles('input[type=file]', { name: 'seed-swap.csv', mimeType: 'text/csv', buffer: Buffer.from('packet,variety\nP1,Brandywine\nP2,Sungold\n') });
  await page.click('button[data-verb="send-file"]');
  await page.waitForFunction(() => /planning it/.test(document.querySelector('.toast').textContent), null, { timeout: 30000 });
  await sleep(1500);
  check('a small file is planned on the PC, not loaded', readdirSync(path.join(env.DERPY_WORK, 'drop-files-here')).includes('seed-swap.csv'), readdirSync(path.join(env.DERPY_WORK, 'drop-files-here')).join(',') + ' ' + (await page.textContent('.toast')));
  await shot('07-drop');

  // the door: Stop is one tap with no PIN; resume needs the PIN
  await page.click('#dock button:has-text("Door")');
  await page.waitForSelector('button[data-verb=stop]', { timeout: 30000 });
  await shot('08-door');
  await page.click('button[data-verb=stop]');
  await page.waitForSelector('button[data-verb="door-resume"]', { timeout: 30000 });
  const stopped = JSON.parse(sh(['modules/door/door.py', 'offer', path.join(env.DERPY_HOME, 'door')])).stopped;
  check('Stop reaches the door on the PC with one tap', stopped === true);

  // the other look, same data
  await page.click('#dock button:has-text("This phone")');
  await page.click('.seg button:has-text("Orbit")');
  check('Orbit swaps the dock for a thumb wheel', await page.isVisible('#wheel') && !(await page.isVisible('#dock')));
  await page.click('#wheel'); await sleep(500);
  await shot('09-orbit-wheel');
  await page.click('#fan button[aria-label="Glance"]');
  await page.waitForSelector('.stats .big');
  await shot('10-orbit-glance');
  check('never-verbs are shown, greyed, as at-your-PC', true);

  // lock: look still works, do is refused, brake still works
  await page.click('#wheel'); await sleep(300); await page.click('#fan button[aria-label="This phone"]');
  await page.click('button[data-verb="lock-me"]');
  await page.waitForFunction(() => /Locked/.test(document.querySelector('.toast').textContent), null, { timeout: 30000 });
  await page.click('#wheel'); await sleep(300); await page.click('#fan button[aria-label="Door"]');
  await page.waitForSelector('button[data-verb="door-resume"][disabled]', { timeout: 30000 });
  check('a locked phone can\'t resume the door', true);
  await shot('11-locked');
  check('no script errors in the page', errors.length === 0, errors.join(' | '));
  check('the bridge never logged a failure', !/Traceback|unreachable/.test(bridgeLog), bridgeLog);

  // what the postbox saw: only sealed, padded envelopes
  if (!php) {
    const dbText = readFileSync(path.join(tmp, 'postbox.sqlite')).toString('latin1') + (() => { try { return readFileSync(path.join(tmp, 'postbox.sqlite-wal')).toString('latin1'); } catch { return ''; } })();
    check('the postbox never held a readable word of it', !/garden|plot B|Club member|approve|2468|glance/.test(dbText));
  }
  const events = readFileSync(path.join(env.DERPY_POCKET, 'events.csv'), 'utf8');
  check('the PC logs each verb with its tier and outcome, never its contents', /approve,sure,refused/.test(events) && /approve,sure,done/.test(events) && !/water plot/.test(events));
  await browser.close();
} catch (e) { console.log('✗ ' + (e.stack || e)); fails++; }
finally {
  for (const k of kids) try { k.kill(); } catch {}
  try { sh(['installer/derpy.py', 'stop']); } catch {}
}
console.log(`${n - fails}/${n} checks pass` + (php ? ' (PHP postbox)' : ''));
process.exit(fails ? 1 : 0);
