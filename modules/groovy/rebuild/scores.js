// SPDX-License-Identifier: Apache-2.0
// DERPYBase, by Team DERPY. (c) 2026 Will Holz. Code: Apache-2.0.
// Pure-JS Standard MIDI File (SMF Type 1), MusicXML (with tuplets + tempo changes),
// and CSV bundle import/export for Groovy's canonical rows.
// Runs identically in Node (module.exports) and Browser (window.GroovyScores).
(function (root) {
  'use strict';

  const GM_DRUM_BY_CH = {
    kick: 36, snare: 38, clap: 39, hat: 42, ohat: 46, shaker: 70,
    tom_low: 45, tom_mid: 47, tom_high: 50, crash: 49, ride: 51, cowbell: 56, conga: 63, tambourine: 54,
  };
  const CH_BY_GM_DRUM = {};
  Object.keys(GM_DRUM_BY_CH).forEach(k => { CH_BY_GM_DRUM[GM_DRUM_BY_CH[k]] = k; });

  const NOTE_SEMI = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
  const SEMI_XML = [
    ['C', 0], ['C', 1], ['D', 0], ['D', 1], ['E', 0], ['F', 0],
    ['F', 1], ['G', 0], ['G', 1], ['A', 0], ['A', 1], ['B', 0],
  ];

  function pitchToMidi(name) {
    if (!name) return null;
    const m = /^([A-Ga-g])([#b]?)(-?\d+)$/.exec(String(name).trim());
    if (!m) return null;
    let s = NOTE_SEMI[m[1].toUpperCase()];
    if (m[2] === '#') s += 1;
    else if (m[2] === 'b') s -= 1;
    return (parseInt(m[3], 10) + 1) * 12 + s;
  }

  function midiToPitch(n) {
    const k = ((Math.round(n) % 12) + 12) % 12;
    const oct = Math.floor(Math.round(n) / 12) - 1;
    const [step, alt] = SEMI_XML[k];
    return step + (alt ? '#' : '') + oct;
  }

  // ---- Standard MIDI File (SMF Type 1) -------------------------------------
  function vlq(n) {
    let v = Math.max(0, Math.round(n));
    const bytes = [v & 0x7f];
    while ((v >>= 7) > 0) bytes.unshift((v & 0x7f) | 0x80);
    return bytes;
  }

  function u16(v) { return [(v >> 8) & 0xff, v & 0xff]; }
  function u32(v) { return [(v >>> 24) & 0xff, (v >>> 16) & 0xff, (v >>> 8) & 0xff, v & 0xff]; }
  function strBytes(s) { return Array.from(String(s)).map(c => c.charCodeAt(0) & 0x7f); }

  function exportMidi(sched, tables) {
    const ppq = 480;
    const bpm = sched.bpm || 100;
    const usPerBeat = Math.round(60000000 / bpm);
    const secPerTick = 60 / bpm / ppq;

    // Group events by channel
    const chOrder = [];
    const byCh = Object.create(null);
    (sched.events || []).forEach(ev => {
      if (!byCh[ev.channel]) { byCh[ev.channel] = []; chOrder.push(ev.channel); }
      byCh[ev.channel].push(ev);
    });

    const tracks = [];
    // Track 0: tempo + time sig
    const t0 = [
      ...vlq(0), 0xff, 0x51, 0x03, (usPerBeat >> 16) & 0xff, (usPerBeat >> 8) & 0xff, usPerBeat & 0xff,
      ...vlq(0), 0xff, 0x58, 0x04, 4, 2, 24, 8,
      ...vlq(0), 0xff, 0x2f, 0x00,
    ];
    tracks.push(t0);

    let nextMidiCh = 0;
    const chMeta = Object.create(null);
    (tables && tables.channels || []).forEach(c => { chMeta[c.channel] = c; });

    chOrder.forEach(chId => {
      const meta = chMeta[chId] || {};
      const isDrum = meta.kind === 'drum' || chId in GM_DRUM_BY_CH;
      let midiCh = isDrum ? 9 : nextMidiCh++;
      if (!isDrum && midiCh === 9) midiCh = nextMidiCh++;
      midiCh = midiCh % 16;

      const msgs = [];
      byCh[chId].forEach(ev => {
        const startTick = Math.max(0, Math.round(ev.time / secPerTick));
        const durTicks = Math.max(1, Math.round(ev.duration / secPerTick));
        const note = isDrum ? (GM_DRUM_BY_CH[chId] || 36) : Math.max(0, Math.min(127, ev.midi != null ? ev.midi : 60));
        const vel = Math.max(1, Math.min(127, Math.round((ev.velocity || 0.7) * 127)));
        msgs.push({ tick: startTick, ord: 1, bytes: [0x90 | midiCh, note, vel] });
        msgs.push({ tick: startTick + durTicks, ord: 0, bytes: [0x80 | midiCh, note, 0] });
      });
      msgs.sort((a, b) => a.tick - b.tick || a.ord - b.ord);

      const nameBytes = strBytes(chId);
      const trk = [...vlq(0), 0xff, 0x03, ...vlq(nameBytes.length), ...nameBytes];
      let lastTick = 0;
      msgs.forEach(m => {
        trk.push(...vlq(m.tick - lastTick), ...m.bytes);
        lastTick = m.tick;
      });
      trk.push(...vlq(0), 0xff, 0x2f, 0x00);
      tracks.push(trk);
    });

    const out = [
      ...strBytes('MThd'), ...u32(6), ...u16(1), ...u16(tracks.length), ...u16(ppq),
    ];
    tracks.forEach(trk => {
      out.push(...strBytes('MTrk'), ...u32(trk.length), ...trk);
    });
    return new Uint8Array(out);
  }

  function importMidi(bytes) {
    const u = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
    let pos = 0;
    function readStr(n) { let s = ''; for (let i = 0; i < n; i++) s += String.fromCharCode(u[pos++]); return s; }
    function readU16() { const v = (u[pos] << 8) | u[pos + 1]; pos += 2; return v; }
    function readU32() { const v = ((u[pos] << 24) >>> 0) + (u[pos + 1] << 16) + (u[pos + 2] << 8) + u[pos + 3]; pos += 4; return v; }
    function readVLQ() { let v = 0; while (pos < u.length) { const b = u[pos++]; v = (v << 7) | (b & 0x7f); if (!(b & 0x80)) break; } return v; }

    if (readStr(4) !== 'MThd') throw new Error('Invalid MIDI header');
    const hdrLen = readU32();
    const format = readU16();
    const nTracks = readU16();
    const ppq = readU16();
    pos = 8 + hdrLen;

    let bpm = 100;
    const tempoChanges = [];
    const notes = [];
    const channelsSeen = new Set();

    for (let t = 0; t < nTracks && pos < u.length; t++) {
      const id = readStr(4);
      const len = readU32();
      const end = pos + len;
      if (id !== 'MTrk') { pos = end; continue; }
      let tick = 0, running = 0, trkName = '';
      const active = Object.create(null);

      while (pos < end) {
        tick += readVLQ();
        let status = u[pos];
        if (status & 0x80) { pos++; running = status; } else status = running;

        if (status === 0xff) {
          const metaType = u[pos++];
          const mLen = readVLQ();
          if (metaType === 0x51 && mLen === 3) {
            const us = (u[pos] << 16) | (u[pos + 1] << 8) | u[pos + 2];
            const tbpm = +(60000000 / us).toFixed(2);
            if (!tempoChanges.length) bpm = tbpm;
            tempoChanges.push({ tick, bpm: tbpm });
          } else if (metaType === 0x03) {
            let s = '';
            for (let i = 0; i < mLen; i++) s += String.fromCharCode(u[pos + i]);
            trkName = s.trim();
          }
          pos += mLen;
        } else if (status === 0xf0 || status === 0xf7) {
          const sLen = readVLQ();
          pos += sLen;
        } else {
          const hi = status & 0xf0;
          const ch = status & 0x0f;
          const d1 = u[pos++];
          const d2 = (hi === 0xc0 || hi === 0xd0) ? 0 : u[pos++];
          const key = ch + ':' + d1;
          if (hi === 0x90 && d2 > 0) {
            if (!active[key]) active[key] = [];
            active[key].push({ tick, vel: d2, ch, note: d1 });
          } else if (hi === 0x80 || (hi === 0x90 && d2 === 0)) {
            const st = active[key] && active[key].shift();
            if (st) {
              if (!active[key].length) delete active[key];
              const stepPos = (st.tick / ppq) * 4;
              const bar = Math.floor(stepPos / 16) + 1;
              const step = Math.round(stepPos) % 16;
              const gate = Math.max(0.25, Math.min(16, +(((tick - st.tick) / ppq) * 4).toFixed(2)));
              const isDrum = ch === 9;
              const channel = isDrum ? (CH_BY_GM_DRUM[d1] || trkName || 'kick') : (trkName || ('ch' + ch));
              channelsSeen.add(channel);
              notes.push({
                pattern: 'bar' + bar,
                bar,
                channel,
                step: String(step),
                pitch: isDrum ? '' : midiToPitch(d1),
                velocity: String(+(st.vel / 127).toFixed(2)),
                semi: '0',
                gate: String(gate),
                chance: '1',
                ratchet: '1',
              });
            }
          }
        }
      }
      pos = end;
    }

    return { format, ppq, bpm, tempoChanges, channels: Array.from(channelsSeen), notes };
  }

  // ---- MusicXML (with tuplets, chords, dynamics, tempo changes) ------------
  function escXml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function exportMusicXML(sched, tables, title) {
    const divisions = 12; // divisible by 4 (16ths) and 3 (triplets/tuplets!)
    const bpm = sched.bpm || 100;
    const chs = Array.from(new Set((sched.events || []).map(e => e.channel)));
    const chMeta = Object.create(null);
    (tables && tables.channels || []).forEach(c => { chMeta[c.channel] = c; });

    const lines = [
      '<?xml version="1.0" encoding="UTF-8"?>',
      '<score-partwise version="4.0">',
      `  <work><work-title>${escXml(title || 'Groovy Song')}</work-title></work>`,
      '  <part-list>',
    ];
    chs.forEach((chId, i) => {
      const m = chMeta[chId] || {};
      lines.push(`    <score-part id="P${i + 1}"><part-name>${escXml(m.name || chId)}</part-name><part-abbreviation>${escXml(chId)}</part-abbreviation></score-part>`);
    });
    lines.push('  </part-list>');

    chs.forEach((chId, i) => {
      const m = chMeta[chId] || {};
      const isDrum = m.kind === 'drum';
      const evs = (sched.events || []).filter(e => e.channel === chId);
      lines.push(`  <part id="P${i + 1}">`);
      for (let b = sched.startBar; b <= sched.endBar; b++) {
        lines.push(`    <measure number="${b}">`);
        if (b === sched.startBar) {
          lines.push(`      <attributes><divisions>${divisions}</divisions><time><beats>4</beats><beat-type>4</beat-type></time><clef><sign>${isDrum ? 'percussion' : (m.kind === 'bass' ? 'F' : 'G')}</sign><line>${isDrum ? '2' : (m.kind === 'bass' ? '4' : '2')}</line></clef></attributes>`);
          lines.push(`      <direction><sound tempo="${bpm}"/></direction>`);
        }
        const barEvs = evs.filter(e => e.bar === b).sort((a, c) => a.step - c.step);
        if (!barEvs.length) {
          lines.push(`      <note><rest/><duration>${divisions * 4}</duration><type>whole</type></note>`);
        } else {
          let cursor = 0; // in divisions (0..48)
          let idx = 0;
          while (idx < barEvs.length) {
            const ev = barEvs[idx];
            const posDiv = Math.round(ev.step * 3); // 16th = 3 divisions
            if (posDiv > cursor) {
              lines.push(`      <note><rest/><duration>${posDiv - cursor}</duration></note>`);
              cursor = posDiv;
            }
            const chordGroup = [ev];
            while (idx + 1 < barEvs.length && barEvs[idx + 1].step === ev.step) {
              chordGroup.push(barEvs[++idx]);
            }
            const durDiv = Math.max(1, Math.min(48 - cursor, Math.round((ev.duration / sched.stepSec) * 3)));
            chordGroup.forEach((cev, ci) => {
              const dyn = Math.round(cev.velocity * 100);
              let pitchXml = '<unpitched><display-step>C</display-step><display-octave>4</display-octave></unpitched>';
              if (!isDrum && cev.midi != null) {
                const k = ((Math.round(cev.midi) % 12) + 12) % 12;
                const oct = Math.floor(Math.round(cev.midi) / 12) - 1;
                const [st, alt] = SEMI_XML[k];
                pitchXml = `<pitch><step>${st}</step>${alt ? `<alter>${alt}</alter>` : ''}<octave>${oct}</octave></pitch>`;
              }
              lines.push(`      <note dynamics="${dyn}">${ci > 0 ? '<chord/>' : ''}${pitchXml}<duration>${durDiv}</duration></note>`);
            });
            cursor = Math.min(48, cursor + durDiv);
            idx++;
          }
          if (cursor < 48) {
            lines.push(`      <note><rest/><duration>${48 - cursor}</duration></note>`);
          }
        }
        lines.push('    </measure>');
      }
      lines.push('  </part>');
    });
    lines.push('</score-partwise>');
    return lines.join('\n');
  }

  function importMusicXML(xmlText) {
    const text = String(xmlText || '');
    const partNames = Object.create(null);
    const spRe = /<score-part\s+id="([^"]+)"[^>]*>([\s\S]*?)<\/score-part>/g;
    let m;
    while ((m = spRe.exec(text))) {
      const abbr = /<part-abbreviation>([^<]+)<\/part-abbreviation>/.exec(m[2]);
      const name = /<part-name>([^<]+)<\/part-name>/.exec(m[2]);
      partNames[m[1]] = (abbr ? abbr[1] : (name ? name[1] : m[1])).trim();
    }

    let bpm = 100;
    const tempoChanges = [];
    const notes = [];
    const partRe = /<part\s+id="([^"]+)"[^>]*>([\s\S]*?)<\/part>/g;
    while ((m = partRe.exec(text))) {
      const ch = partNames[m[1]] || m[1];
      const partBody = m[2];
      let divisions = 4;
      const measRe = /<measure\s+number="([^"]+)"[^>]*>([\s\S]*?)<\/measure>/g;
      let mm;
      while ((mm = measRe.exec(partBody))) {
        const bar = parseInt(mm[1], 10) || 1;
        const body = mm[2];
        const divM = /<divisions>(\d+)<\/divisions>/.exec(body);
        if (divM) divisions = Math.max(1, parseInt(divM[1], 10));
        const tempoM = /tempo="([\d.]+)"/.exec(body);
        if (tempoM) {
          const tb = parseFloat(tempoM[1]);
          if (!tempoChanges.length) bpm = tb;
          tempoChanges.push({ bar, bpm: tb });
        }

        let cursorDiv = 0;
        let lastNoteStart = 0;
        const noteRe = /<note([^>]*)>([\s\S]*?)<\/note>/g;
        let nm;
        while ((nm = noteRe.exec(body))) {
          const attrs = nm[1] || '';
          const nb = nm[2];
          const isRest = /<rest\b/.test(nb);
          const isChord = /<chord\b/.test(nb);
          const durM = /<duration>(\d+)<\/duration>/.exec(nb);
          let dur = durM ? parseInt(durM[1], 10) : divisions;
          // Support tuplets (<time-modification>) cleanly
          const actM = /<actual-notes>(\d+)<\/actual-notes>/.exec(nb);
          const normM = /<normal-notes>(\d+)<\/normal-notes>/.exec(nb);
          const tupletRatio = (actM && normM) ? (parseInt(normM[1], 10) / parseInt(actM[1], 10)) : 1;

          const startDiv = isChord ? lastNoteStart : cursorDiv;
          if (!isChord) {
            lastNoteStart = cursorDiv;
            cursorDiv += dur;
          }
          if (isRest) continue;

          const stepFloat = (startDiv / divisions) * 4;
          const step = Math.max(0, Math.min(15, Math.round(stepFloat)));
          const gate = Math.max(0.25, Math.min(16, +((dur / divisions) * 4 * (actM ? 1 : tupletRatio)).toFixed(2)));
          const dynM = /dynamics="([\d.]+)"/.exec(attrs);
          const vel = dynM ? Math.max(0.01, Math.min(1, +(parseFloat(dynM[1]) / 100).toFixed(2))) : 0.75;

          let pitch = '';
          const pM = /<pitch>([\s\S]*?)<\/pitch>/.exec(nb);
          if (pM) {
            const st = (/<step>([A-G])<\/step>/.exec(pM[1]) || [])[1] || 'C';
            const alt = parseInt((/<alter>(-?\d+)<\/alter>/.exec(pM[1]) || [])[1] || '0', 10);
            const oct = parseInt((/<octave>(-?\d+)<\/octave>/.exec(pM[1]) || [])[1] || '4', 10);
            const midi = (oct + 1) * 12 + NOTE_SEMI[st] + alt;
            pitch = midiToPitch(midi);
          }

          notes.push({
            pattern: 'bar' + bar,
            bar,
            channel: ch,
            step: String(step),
            pitch,
            velocity: String(vel),
            semi: '0',
            gate: String(gate),
            chance: '1',
            ratchet: '1',
            tuplet: actM ? `${actM[1]}:${normM[1]}` : '',
          });
        }
      }
    }
    return { bpm, tempoChanges, notes };
  }

  // ---- CSV export/import for any Groovy table ------------------------------
  function toCsv(rows) {
    if (!rows || !rows.length) return '';
    const cols = Object.keys(rows[0]);
    const esc = v => {
      const s = v == null ? '' : String(v);
      return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
    };
    return [cols.join(',')].concat(rows.map(r => cols.map(c => esc(r[c])).join(','))).join('\n');
  }

  const API = {
    GM_DRUM_BY_CH,
    exportMidi,
    importMidi,
    exportMusicXML,
    importMusicXML,
    toCsv,
  };

  if (typeof module !== 'undefined' && module.exports) module.exports = API;
  else root.GroovyScores = API;
})(typeof window !== 'undefined' ? window : globalThis);
