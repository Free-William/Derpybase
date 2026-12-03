// SPDX-License-Identifier: Apache-2.0
// Records hybrid.html's two self-playing scenes through capture.js (lossless frames). Run: node rec_hybrid.js [transpose|hybrid]
// then ./encode.sh hybrid-transpose 900 10 64 semantic-motion-hybrid-transpose   and   ./encode.sh hybrid-layer 900 10 64 semantic-motion-hybrid-layer
const { open } = require('./capture');
const path = require('path');
const NAME = {transpose: 'hybrid-transpose', hybrid: 'hybrid-layer'};
(async () => {
  for (const s of process.argv[2] ? [process.argv[2]] : ['transpose', 'hybrid']){
    const c = await open('file://' + path.resolve(__dirname, 'hybrid.html') + '?rec=1&scene=' + s, {name: NAME[s], W: 1280, H: 720, settle: +(process.env.LEAD || 1400)});
    await c.start();
    await c.page.waitForFunction(() => window.DONE === true, null, {timeout: 120000});
    await c.stop(120);   // the scene holds its result 4 s, then fades to its opening, so the loop needs no extra hold
  }
})();
