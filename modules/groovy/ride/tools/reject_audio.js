// node tools/reject_audio.js <groovy-daw.html> <outdir>
// Renders the sound behind two rejected ideas from the song rows: the slot-machine knob (the Keys filter jumps to a
// random value every half bar, seeded so it is the same every time) and the plain mix for the loudness comparison.
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
(async () => {
  const [,, file, out] = process.argv; fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto('file://' + path.resolve(file)); await p.waitForSelector('body[data-ready]');
  const save = async (name, fn) => { const b64 = await p.evaluate(fn); fs.writeFileSync(path.join(out, name), Buffer.from(b64, 'base64')); };
  const enc = `async (buf) => { const u = new Uint8Array(await DAW.wav(buf).arrayBuffer()); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); }`;
  await save('plain.wav', new Function(`return (async () => { const enc = ${enc}; return enc(await DAW.render()); })()`));
  await save('slot.wav', new Function(`return (async () => { const enc = ${enc}; let x = 7;
    const rnd = () => (x = (x * 16807) % 2147483647) / 2147483647;
    for (let bar = 0; bar < 16; bar += .5) DAW.rows.automation.push({ param: 'keys.cutoff', bar: String(bar), value: String(Math.round(80 + rnd() * 9000)) });
    return enc(await DAW.render()); })()`));
  await b.close(); console.log('ok');
})();
