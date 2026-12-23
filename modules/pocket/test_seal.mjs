// The phone's seal against the PC's test vectors: node test_seal.mjs (vectors from `pocket.py vectors`).
import { readFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const here = path.dirname(fileURLToPath(import.meta.url));
(0, eval)(readFileSync(path.join(here, 'app/seal.js'), 'utf8'));
const S = globalThis.PocketSeal;
const PY = (() => {
  if (process.env.PYTHON) return process.env.PYTHON;
  for (const cand of process.platform === 'win32' ? ['python', 'python3'] : ['python3', 'python']) {
    try { execFileSync(cand, ['--version'], { stdio: 'ignore' }); return cand; } catch {}
  }
  return 'python3';
})();
const V = JSON.parse(execFileSync(PY, [path.join(here, 'pocket.py'), 'vectors']));
let fails = 0;
function check(name, ok) { console.log((ok ? '✓ ' : '✗ ') + name); if (!ok) fails++; }
const k = await S.keysFrom(S.unb64u(V.secret));
check('mailbox names match', k.toBox === V.to_box && k.toPhone === V.to_phone);
check('pin salt matches', S.b64u(k.pinSalt) === V.pin_salt);
const env = await S.seal(k, 'p2b', V.plain, S.unb64u(V.envelope.n));
check('same envelope byte for byte', JSON.stringify(env) === JSON.stringify(V.envelope));
check('opens the PC\'s envelope', JSON.stringify(await S.open(k, 'p2b', V.envelope)) === JSON.stringify(V.plain));
const pk = await S.pinKeyBytes(k, V.pin);
check('PIN key matches', S.b64u(pk) === V.pin_key);
check('PIN proof matches', (await S.pinProof(pk, 7, 'approve')) === V.pin_proof_7_approve);
check('confirm code matches', (await S.confirmCode(k, V.envelope)) === V.confirm);
const bad = { ...V.envelope, c: V.envelope.c.slice(0, -2) + (V.envelope.c.endsWith('A') ? 'BA' : 'AA') };
let refused = false; try { await S.open(k, 'p2b', bad); } catch (e) { refused = /seal/.test(e.message); }
check('a flipped byte is refused', refused);
refused = false; try { await S.open(k, 'b2p', V.envelope); } catch (e) { refused = true; }
check('the wrong direction is refused (no reflecting a request back)', refused);
const long = await S.seal(k, 'b2p', { s: 'x'.repeat(300) });
check('padded to 256-byte blocks', S.unb64u(long.c).length === 512);
process.exit(fails ? 1 : 0);
