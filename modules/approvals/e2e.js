// SPDX-License-Identifier: Apache-2.0
// Drives the real approval page with Chromium's virtual authenticator (a passkey that checks the user, as a phone's
// PIN or fingerprint would). node e2e.js <pairing link> <request link>  -> prints {"fingerprint", "shown", ...}
const { chromium } = require('playwright');
const [pairLink, reqLink] = process.argv.slice(2);
(async () => {
  const browser = await chromium.launch(); const page = await (await browser.newContext()).newPage();
  const errs = []; page.on('pageerror', e => errs.push(e.message));
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('WebAuthn.enable');
  const {authenticatorId} = await cdp.send('WebAuthn.addVirtualAuthenticator', {options: {protocol: 'ctap2', transport: 'internal',
    hasResidentKey: true, hasUserVerification: true, isUserVerified: true, automaticPresenceSimulation: true}});
  const out = {};
  // pair
  await page.goto(pairLink); await page.click('button'); await page.waitForSelector('.fp', {timeout: 15000});
  out.fingerprint = (await page.textContent('.fp')).trim();
  // a request the owner can't confirm with a PIN or fingerprint is not signed
  await cdp.send('WebAuthn.setUserVerified', {authenticatorId, isUserVerified: false});
  await page.goto('about:blank'); await page.goto(reqLink); await page.waitForSelector('.what');
  await page.click('button:not(.ghost)'); await page.waitForSelector('.msg', {timeout: 15000});
  out.refusedWithoutPin = (await page.getAttribute('.msg', 'class')).includes('bad');
  // a request that isn't in canonical form is refused before anything is signed
  const u = new URL(reqLink), q = new URLSearchParams(u.hash.slice(1));
  const raw = Buffer.from(q.get('r'), 'base64url').toString(); q.set('r', Buffer.from(JSON.stringify(JSON.parse(raw), null, 1)).toString('base64url'));
  await page.goto('about:blank'); await page.goto(u.origin + '/#' + q.toString()); await page.waitForSelector('.msg', {timeout: 15000});
  out.refusedMalformed = (await page.getAttribute('.msg', 'class')).includes('bad') && !(await page.$('.what'));
  // approve
  await cdp.send('WebAuthn.setUserVerified', {authenticatorId, isUserVerified: true});
  await page.goto('about:blank'); await page.goto(reqLink); await page.waitForSelector('.what');
  out.shown = (await page.textContent('.what')).trim();
  out.cmdShown = (await page.textContent('pre.cmd')).trim();
  await page.click('button:not(.ghost)'); await page.waitForSelector('.msg', {timeout: 15000});
  out.result = (await page.textContent('.msg')).trim();
  out.errors = errs;
  await browser.close();
  console.log(JSON.stringify(out));
  process.exit(out.result.startsWith('Approved and delivered') && !errs.length ? 0 : 1);
})().catch(e => { console.error(e); process.exit(2); });
