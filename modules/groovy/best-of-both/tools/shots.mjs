// best-of-both: screenshots of the fork's new pieces (pictures/*.png)
import { createRequire } from 'node:module'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const require = createRequire(import.meta.url); const { chromium } = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1360, height: 860 }, deviceScaleFactor: Number(process.env.DSF || 1) });
await p.goto('file://' + path.join(ROOT, 'index.html')); await p.waitForTimeout(400);
const shot = async (name, prep, key) => { await p.evaluate(prep); if (key) { await p.keyboard.press('1'); await p.keyboard.press(key); } await p.waitForTimeout(250); await p.screenshot({ path: path.join(ROOT, 'pictures', name + '.png') }); };
await shot('arrange-takes-lanes', () => { const a = window.__GROOVY_APP__; a.bob.state.selectedTrack = 'lead'; a.bob.state.activeDock = 'pianoroll'; a.bob.state.selClips = ['c10', 'c11', 'c12']; a.audio.seek(13.5); }, '3');
await shot('sampler', () => { const a = window.__GROOVY_APP__; a.bob.state.selectedTrack = 'chops'; }, '5');
await shot('makers', () => {}, '8');
await b.close();
