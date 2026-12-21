/* HUD kit (Claude's blind take): four game heads-up-display looks over the team ledger, every piece drawn by math
   from the ledger's rows. No images: frames are paths, avatars are sigils from a hash of the name, gauges are arcs,
   orbs and needles, widgets are radar, party frames, a lap chart and a minimap. Looks are rows (looks.csv).
   Renderer per look: svg or canvas2d need no GPU; webgl2 looks fall back to canvas2d when there is no GPU (or ?gpu=0). */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var qs = new URLSearchParams(location.search);
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var FAM = {claude: '#ff7a3d', chatgpt: '#2bd39a', gemini: '#5b8cff'};
  var K = {};  // the kit: generic pieces any Studio view can take

  function el(tag, a, kids) {
    var n = document.createElementNS(NS, tag);
    for (var k in a) if (k === 'text') n.textContent = a[k]; else n.setAttribute(k, a[k]);
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function h(tag, a, kids) {
    var n = document.createElement(tag);
    for (var k in a) if (k === 'text') n.textContent = a[k]; else n.setAttribute(k, a[k]);
    (kids || []).forEach(function (c) { if (c) n.appendChild(c); });
    return n;
  }
  function hash(s) { var x = 2166136261; for (var i = 0; i < s.length; i++) { x ^= s.charCodeAt(i); x = Math.imul(x, 16777619); } return x >>> 0; }
  function fmt(n) { n = +n || 0; return n >= 1e9 ? (n / 1e9).toFixed(1) + 'G' : n >= 1e6 ? (n / 1e6).toFixed(1) + 'M' : n >= 1e3 ? (n / 1e3).toFixed(1) + 'k' : String(Math.round(n)); }
  function polar(cx, cy, r, a) { return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; }
  K.el = el;

  // ---------------------------------------------------------------- frames: a border path for any w x h box
  K.frame = function (style, w, hgt, s) {
    s = s || 12;
    if (style === 'bracket') {  // four corner brackets
      var p = [];
      [[0, 0, 1, 1], [w, 0, -1, 1], [0, hgt, 1, -1], [w, hgt, -1, -1]].forEach(function (c) {
        p.push('M' + (c[0] + c[2] * s * 1.6) + ',' + c[1] + 'H' + c[0] + 'V' + (c[1] + c[3] * s * 1.6));
      });
      return p.join('');
    }
    if (style === 'bevel') return 'M' + s + ',0H' + (w - s) + 'L' + w + ',' + s + 'V' + (hgt - s) + 'L' + (w - s) + ',' + hgt + 'H' + s + 'L0,' + (hgt - s) + 'V' + s + 'Z';
    if (style === 'chevron') {  // cut top-left and bottom-right, a notch row along the top
      var d = 'M' + s * 1.5 + ',0';
      for (var x = s * 3; x < w - s * 3; x += s) d += 'L' + x + ',0L' + (x + s / 2) + ',' + s / 3 + 'L' + (x + s) + ',0';
      return d + 'H' + w + 'V' + (hgt - s * 1.5) + 'L' + (w - s * 1.5) + ',' + hgt + 'H0V' + s * 1.5 + 'Z';
    }
    // scallop: a sine edge all the way round, amplitude a, one bump per ~2s px
    var a = s / 4, pts = [], per = 2 * s, i, n;
    function edge(x0, y0, x1, y1, nx, ny) {
      var len = Math.hypot(x1 - x0, y1 - y0); n = Math.max(2, Math.round(len / per)) * 8;
      for (i = 0; i <= n; i++) {
        var t = i / n, off = a * Math.sin(t * Math.PI * 2 * (n / 8));
        pts.push((x0 + (x1 - x0) * t + nx * off).toFixed(1) + ',' + (y0 + (y1 - y0) * t + ny * off).toFixed(1));
      }
    }
    edge(a, a, w - a, a, 0, -1); edge(w - a, a, w - a, hgt - a, 1, 0); edge(w - a, hgt - a, a, hgt - a, 0, 1); edge(a, hgt - a, a, a, -1, 0);
    return 'M' + pts.join('L') + 'Z';
  };
  K.frameOver = function (node, look) {  // an SVG frame that follows the node's size
    var svg = el('svg', {'class': 'hud-frame', 'aria-hidden': 'true'});
    node.classList.add('hud-framed');
    node.appendChild(svg);
    function draw() {
      var w = node.clientWidth, hh = node.clientHeight;
      svg.setAttribute('viewBox', '0 0 ' + w + ' ' + hh);
      svg.textContent = '';
      svg.appendChild(el('path', {d: K.frame(look.frame, w, hh, 12), fill: 'none', stroke: look.accent, 'stroke-width': 2,
                                  'vector-effect': 'non-scaling-stroke'}));
    }
    draw();
    if (window.ResizeObserver) new ResizeObserver(draw).observe(node);
  };

  // ---------------------------------------------------------------- sigil: an avatar from a hash of the name
  K.sigil = function (name, size, color) {
    var x = hash(name), pts = 5 + x % 5, inner = 0.35 + (x >> 4) % 30 / 100, rot = (x >> 9) % 360 * Math.PI / 180;
    var c = size / 2, d = '';
    for (var i = 0; i < pts * 2; i++) {
      var r = (i % 2 ? inner : 0.92) * c, p = polar(c, c, r, rot + i * Math.PI / pts);
      d += (i ? 'L' : 'M') + p[0].toFixed(1) + ',' + p[1].toFixed(1);
    }
    return el('svg', {width: size, height: size, viewBox: '0 0 ' + size + ' ' + size, 'class': 'hud-sigil', role: 'img', 'aria-label': name}, [
      el('circle', {cx: c, cy: c, r: c - 1, fill: 'none', stroke: color, 'stroke-opacity': .5}),
      el('path', {d: d + 'Z', fill: color, 'fill-opacity': .85}),
      el('text', {x: c, y: c + size * 0.12, 'text-anchor': 'middle', 'font-size': size * 0.34, fill: '#000', 'font-weight': 700, text: name[0]})]);
  };

  // ---------------------------------------------------------------- cell glyphs: one task x member cell
  K.cell = function (style, o) {
    var keys = Object.keys(o.roles).sort(function (a, b) { return o.roles[b] - o.roles[a]; });
    var main = o.color(keys[0]), r = o.r, cx = o.cx, cy = o.cy, g = el('g', {});
    var sides = {hex: 6, diamond: 4, square: 4, shield: 0}[style];
    var shape;
    if (style === 'shield') {
      shape = 'M' + (cx - r) + ',' + (cy - r) + 'H' + (cx + r) + 'V' + cy + 'Q' + (cx + r) + ',' + (cy + r * 0.8) + ' ' + cx + ',' + (cy + r * 1.15) +
              'Q' + (cx - r) + ',' + (cy + r * 0.8) + ' ' + (cx - r) + ',' + cy + 'Z';
    } else {
      var rot = style === 'square' ? Math.PI / 4 : style === 'hex' ? Math.PI / 6 : 0, pts = [];
      for (var i = 0; i < sides; i++) pts.push(polar(cx, cy, r * (style === 'square' ? 1.25 : 1.05), rot + i * 2 * Math.PI / sides).map(function (v) { return v.toFixed(1); }).join(','));
      shape = 'M' + pts.join('L') + 'Z';
    }
    g.appendChild(el('path', {d: shape, fill: main, stroke: '#000', 'stroke-opacity': .35}));
    // one tick per extra role, round the shape, each in its role's colour: how varied the work was, at a glance
    keys.slice(1).forEach(function (k, j) {
      var a = -Math.PI / 2 + (j + 1) * 2 * Math.PI / keys.length, p = polar(cx, cy, r + 3, a);
      g.appendChild(el('circle', {cx: p[0].toFixed(1), cy: p[1].toFixed(1), r: 2.2, fill: o.color(k)}));
    });
    g.appendChild(el('title', {text: o.member.name + ' on ' + o.task.task + ': ' + keys.map(function (k) { return k + ' ' + o.roles[k]; }).join(', ')}));
    return g;
  };

  // ---------------------------------------------------------------- gauges: one per cloud AI
  function series(L, m) {
    var days = Array.from(new Set(L.usage.map(function (u) { return u.day; }))).sort();
    var rows = L.usage.filter(function (u) { return u.member === m; });
    var tok = rows.reduce(function (a, u) { return a + (+u.tokens || 0); }, 0);
    var unit = tok ? 'tokens' : 'seconds';
    var per = days.map(function (d) { return rows.filter(function (u) { return u.day === d; }).reduce(function (a, u) { return a + (+u[unit] || 0); }, 0); });
    var bytes = rows.reduce(function (a, u) { return a + (+u.bytes || 0); }, 0);
    var tasks = (L.byMember[m] || {}).tasks || 0;
    var today = per[per.length - 1] || 0, best = Math.max.apply(null, per.concat([1]));
    var total = per.reduce(function (a, b) { return a + b; }, 0);
    return {days: days, per: per, unit: unit, bytes: bytes, tasks: +tasks, today: today, best: best, total: total};
  }
  K.series = series;
  function label(v, unit) { return unit === 'tokens' ? fmt(v) + ' tok' : (v / 3600).toFixed(1) + ' h'; }

  K.gauge = {
    arc: function (s, look, name, color) {  // today against the best day, as a 270-degree arc, ticks every 10%
      var w = 150, c = 75, r = 56, a0 = Math.PI * 0.75, span = Math.PI * 1.5, f = Math.min(1, s.today / s.best);
      var svg = el('svg', {viewBox: '0 0 ' + w + ' 130', 'class': 'hud-gauge'});
      function arc(r1, from, to) {
        var p0 = polar(c, c, r1, from), p1 = polar(c, c, r1, to);
        return 'M' + p0[0] + ',' + p0[1] + 'A' + r1 + ',' + r1 + ' 0 ' + (to - from > Math.PI ? 1 : 0) + ' 1 ' + p1[0] + ',' + p1[1];
      }
      svg.appendChild(el('path', {d: arc(r, a0, a0 + span), stroke: look.line, 'stroke-width': 10, fill: 'none'}));
      svg.appendChild(el('path', {d: arc(r, a0, a0 + span * Math.max(f, 0.002)), stroke: color, 'stroke-width': 10, fill: 'none', 'class': 'hud-glow'}));
      for (var i = 0; i <= 10; i++) {
        var a = a0 + span * i / 10, p = polar(c, c, r + 9, a), q = polar(c, c, r + 14, a);
        svg.appendChild(el('line', {x1: p[0], y1: p[1], x2: q[0], y2: q[1], stroke: look.muted}));
      }
      svg.appendChild(el('text', {x: c, y: c + 2, 'text-anchor': 'middle', 'class': 'hud-big', fill: look.ink, text: label(s.today, s.unit)}));
      svg.appendChild(el('text', {x: c, y: c + 20, 'text-anchor': 'middle', 'class': 'hud-small', fill: look.muted, text: Math.round(f * 100) + '% of best day'}));
      svg.appendChild(el('text', {x: c, y: 124, 'text-anchor': 'middle', 'class': 'hud-name', fill: color, text: name}));
      return svg;
    },
    orb: function (s, look, name, color) {  // a health bar for the fortnight and a mana orb of bandwidth with a sine surface
      var svg = el('svg', {viewBox: '0 0 220 110', 'class': 'hud-gauge'});
      svg.appendChild(K.sigil(name, 44, color)).setAttribute('x', 8);
      svg.lastChild.setAttribute('y', 8);
      svg.appendChild(el('text', {x: 60, y: 24, 'class': 'hud-name', fill: color, text: name}));
      var f = Math.min(1, s.today / s.best);
      svg.appendChild(el('rect', {x: 60, y: 32, width: 100, height: 10, rx: 5, fill: look.line}));
      svg.appendChild(el('rect', {x: 60, y: 32, width: Math.max(2, 100 * f), height: 10, rx: 5, fill: color}));
      svg.appendChild(el('text', {x: 60, y: 58, 'class': 'hud-small', fill: look.muted, text: label(s.today, s.unit) + ' today · ' + s.tasks + ' quests'}));
      var lvl = Math.min(1, Math.log10(1 + s.bytes) / 8), cx = 190, cy = 40, r = 24, top = cy + r - 2 * r * lvl, d = 'M' + (cx - r) + ',' + top;
      for (var x = -r; x <= r; x += 2) d += 'L' + (cx + x) + ',' + (top + 2.5 * Math.sin(x / 4)).toFixed(1);
      d += 'L' + (cx + r) + ',' + (cy + r) + 'L' + (cx - r) + ',' + (cy + r) + 'Z';
      var id = 'orb' + hash(name);
      svg.appendChild(el('clipPath', {id: id}, [el('circle', {cx: cx, cy: cy, r: r})]));
      svg.appendChild(el('circle', {cx: cx, cy: cy, r: r, fill: look.line}));
      svg.appendChild(el('path', {d: d, fill: look.accent2, 'clip-path': 'url(#' + id + ')', 'class': 'hud-wave'}));
      svg.appendChild(el('circle', {cx: cx, cy: cy, r: r, fill: 'none', stroke: look.accent, 'stroke-width': 2}));
      svg.appendChild(el('text', {x: cx, y: cy + r + 14, 'text-anchor': 'middle', 'class': 'hud-small', fill: look.muted, text: fmt(s.bytes) + 'B'}));
      // a fortnight of days as pips under the bar
      s.per.forEach(function (v, i) {
        svg.appendChild(el('rect', {x: 60 + i * (100 / s.per.length), y: 70, width: Math.max(1, 100 / s.per.length - 1.5), height: 4 + 22 * v / s.best, fill: color, 'fill-opacity': .75}));
      });
      return svg;
    },
    tach: function (s, look, name, color) {  // a canvas tachometer: the needle is today against the best day, redline at 85%
      var cv = h('canvas', {width: 200, height: 120, 'class': 'hud-gauge', role: 'img', 'aria-label': name + ' ' + label(s.today, s.unit)});
      var g = cv.getContext('2d'), c = [100, 96], r = 78, a0 = Math.PI, span = Math.PI, f = Math.min(1, s.today / s.best);
      g.lineWidth = 8; g.strokeStyle = look.line; g.beginPath(); g.arc(c[0], c[1], r, a0, a0 + span); g.stroke();
      g.strokeStyle = look.accent; g.beginPath(); g.arc(c[0], c[1], r, a0 + span * 0.85, a0 + span); g.stroke();
      g.lineWidth = 2; g.strokeStyle = look.muted;
      for (var i = 0; i <= 20; i++) {
        var a = a0 + span * i / 20, p = polar(c[0], c[1], r - 8, a), q = polar(c[0], c[1], r - (i % 5 ? 13 : 20), a);
        g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.stroke();
      }
      var n = polar(c[0], c[1], r - 16, a0 + span * f);
      g.strokeStyle = color; g.lineWidth = 4; g.beginPath(); g.moveTo(c[0], c[1]); g.lineTo(n[0], n[1]); g.stroke();
      g.fillStyle = look.ink; g.beginPath(); g.arc(c[0], c[1], 6, 0, 7); g.fill();
      g.font = '600 22px ' + look.font; g.textAlign = 'center'; g.fillText(label(s.today, s.unit), c[0], c[1] - 26);
      g.font = '600 14px ' + look.font; g.fillStyle = color; g.fillText(name.toUpperCase(), c[0], 16);
      return cv;
    },
    resource: function (s, look, name, color) {  // a command-bar counter with a 14-cell supply strip
      var svg = el('svg', {viewBox: '0 0 220 60', 'class': 'hud-gauge'});
      svg.appendChild(el('path', {d: K.frame('bevel', 218, 58, 8), transform: 'translate(1,1)', fill: look.panel, stroke: color}));
      svg.appendChild(K.sigil(name, 30, color)); svg.lastChild.setAttribute('x', 8); svg.lastChild.setAttribute('y', 6);
      svg.appendChild(el('text', {x: 46, y: 22, 'class': 'hud-big', fill: look.ink, text: label(s.total, s.unit)}));
      svg.appendChild(el('text', {x: 150, y: 22, 'class': 'hud-small', fill: look.muted, text: fmt(s.bytes) + 'B'}));
      s.per.forEach(function (v, i) {
        var on = v > 0 ? 0.25 + 0.75 * v / s.best : 0.08;
        svg.appendChild(el('rect', {x: 46 + i * (164 / s.per.length), y: 32, width: 164 / s.per.length - 2, height: 18, fill: color, 'fill-opacity': on.toFixed(2)}));
      });
      return svg;
    }
  };

  // ---------------------------------------------------------------- widgets: drawn to a canvas, GPU where it helps
  function gl2(cv) {
    if (qs.get('gpu') === '0') return null;
    try { return cv.getContext('webgl2', {premultipliedAlpha: false}); } catch (e) { return null; }
  }
  function blips(L) {  // every member with work: angle from its kind, radius from how long since it last worked
    var kinds = ['human', 'cloud-ai', 'community', 'local-model', 'tool', 'code'];
    var last = L.contributions.reduce(function (a, c) { return c.at > a ? c.at : a; }, '');
    var tLast = Date.parse(last) || Date.now();
    return L.members.filter(function (m) { return +m.tasks > 0; }).map(function (m) {
      var age = m.last ? (tLast - Date.parse(m.last)) / 86400000 : 14;
      var k = kinds.indexOf(m.kind), jitter = (hash(m.member) % 100) / 100;
      return {m: m, a: (k + 0.2 + 0.6 * jitter) / kinds.length * 2 * Math.PI, r: Math.min(1, 0.12 + age / 14),
              size: 3 + Math.sqrt(+m.tasks) / 2, color: FAM[m.member] || '#e8e8e8'};
    });
  }
  K.radar = function (L, look, box, gpu) {
    var cv = h('canvas', {width: 260, height: 260, 'class': 'hud-widget', role: 'img', 'aria-label': 'Radar: members by kind and how recently they worked'});
    box.appendChild(cv);
    var bs = blips(L), gl = gpu && gl2(cv);
    box.appendChild(h('div', {'class': 'hud-cap', text: gl ? 'radar · WebGL2' : 'radar · Canvas 2D (no GPU)'}));
    if (gl) return radarGL(gl, cv, bs, look);
    var g = cv.getContext('2d'), t0 = performance.now();
    function frame(now) {
      var sweep = reduce ? 0.6 : ((now - t0) / 4000 % 1) * 2 * Math.PI, c = 130, R = 120;
      g.fillStyle = look.bg; g.fillRect(0, 0, 260, 260);
      g.strokeStyle = look.line; g.lineWidth = 1;
      for (var i = 1; i <= 4; i++) { g.beginPath(); g.arc(c, c, R * i / 4, 0, 7); g.stroke(); }
      for (i = 0; i < 6; i++) { var p = polar(c, c, R, i * Math.PI / 3); g.beginPath(); g.moveTo(c, c); g.lineTo(p[0], p[1]); g.stroke(); }
      var grd = g.createConicGradient ? g.createConicGradient(sweep - 0.6, c, c) : null;
      if (grd) { grd.addColorStop(0, 'rgba(56,225,255,0)'); grd.addColorStop(0.095, 'rgba(56,225,255,.35)'); grd.addColorStop(0.1, 'rgba(56,225,255,0)'); g.fillStyle = grd; g.beginPath(); g.arc(c, c, R, 0, 7); g.fill(); }
      bs.forEach(function (b) {
        var p = polar(c, c, R * b.r, b.a), since = ((sweep - b.a) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI);
        g.globalAlpha = reduce ? 0.9 : 0.35 + 0.65 * Math.exp(-since);
        g.fillStyle = b.color; g.beginPath(); g.arc(p[0], p[1], b.size, 0, 7); g.fill();
      });
      g.globalAlpha = 1;
      if (!reduce && document.body.contains(cv)) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  };
  function radarGL(gl, cv, bs, look) {  // blips as point sprites with a glow; the sweep is a fragment-shader angle test
    var vs = '#version 300 es\nin vec2 p;in float s;in vec3 c;out vec3 vc;out float va;uniform float t;void main(){gl_Position=vec4(p,0,1);gl_PointSize=s;vc=c;float a=atan(p.y,p.x);va=a;}';
    var fs = '#version 300 es\nprecision mediump float;in vec3 vc;in float va;uniform float t;out vec4 o;void main(){vec2 q=gl_PointCoord*2.-1.;float d=dot(q,q);if(d>1.)discard;float since=mod(t-va,6.2831);float lit=.35+.65*exp(-since);o=vec4(vc*(1.2-d),(1.-d)*lit);}';
    var bg = '#version 300 es\nin vec2 p;out vec2 uv;void main(){uv=p;gl_Position=vec4(p,0,1);}';
    var bgf = '#version 300 es\nprecision mediump float;in vec2 uv;uniform float t;uniform vec3 ac;uniform vec3 ln;out vec4 o;void main(){float r=length(uv);if(r>0.93)discard;float a=atan(uv.y,uv.x);float since=mod(t-a,6.2831);float sw=exp(-since*3.)*.5;float ring=smoothstep(.012,0.,abs(fract(r*4.3)-.5)-.48);float spoke=smoothstep(.01,0.,abs(sin(a*3.))*r);vec3 col=ln*max(ring,spoke)+ac*sw;o=vec4(col,max(max(ring,spoke)*.8,sw));}';
    function prog(a, b) {
      var p = gl.createProgram();
      [[gl.VERTEX_SHADER, a], [gl.FRAGMENT_SHADER, b]].forEach(function (x) { var s = gl.createShader(x[0]); gl.shaderSource(s, x[1]); gl.compileShader(s); gl.attachShader(p, s); });
      gl.linkProgram(p); return p;
    }
    function rgb(hex) { var n = parseInt(hex.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; }
    var P = prog(vs, fs), B = prog(bg, bgf), data = [];
    bs.forEach(function (b) { var c = rgb(b.color.length === 7 ? b.color : '#e8e8e8'); data.push(Math.cos(b.a) * b.r * 0.92, Math.sin(b.a) * b.r * 0.92, b.size * 4, c[0], c[1], c[2]); });
    var vb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    var quad = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quad); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
    var t0 = performance.now(), ac = rgb(look.accent), ln = rgb(look.line);
    function frame(now) {
      var t = reduce ? 0.6 : (now - t0) / 4000 * 6.2831;
      gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(B); gl.bindBuffer(gl.ARRAY_BUFFER, quad);
      var pb = gl.getAttribLocation(B, 'p'); gl.enableVertexAttribArray(pb); gl.vertexAttribPointer(pb, 2, gl.FLOAT, false, 0, 0);
      gl.uniform1f(gl.getUniformLocation(B, 't'), t); gl.uniform3fv(gl.getUniformLocation(B, 'ac'), ac); gl.uniform3fv(gl.getUniformLocation(B, 'ln'), ln);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); gl.disableVertexAttribArray(pb);
      gl.useProgram(P); gl.bindBuffer(gl.ARRAY_BUFFER, vb);
      var lp = gl.getAttribLocation(P, 'p'), ls = gl.getAttribLocation(P, 's'), lc = gl.getAttribLocation(P, 'c');
      [lp, ls, lc].forEach(function (l) { gl.enableVertexAttribArray(l); });
      gl.vertexAttribPointer(lp, 2, gl.FLOAT, false, 24, 0); gl.vertexAttribPointer(ls, 1, gl.FLOAT, false, 24, 8); gl.vertexAttribPointer(lc, 3, gl.FLOAT, false, 24, 12);
      gl.uniform1f(gl.getUniformLocation(P, 't'), t);
      gl.drawArrays(gl.POINTS, 0, bs.length);
      [lp, ls, lc].forEach(function (l) { gl.disableVertexAttribArray(l); });
      if (!reduce && document.body.contains(cv)) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  K.party = function (L, look, box) {  // the most active members as party frames, latest quest under each
    var ms = L.members.filter(function (m) { return +m.tasks > 0; }).sort(function (a, b) { return b.tasks - a.tasks; }).slice(0, 6);
    var max = Math.max.apply(null, ms.map(function (m) { return +m.tasks; }).concat([1]));
    var wrap = h('div', {'class': 'hud-party'});
    ms.forEach(function (m) {
      var last = L.contributions.filter(function (c) { return c.member === m.member; }).sort(function (a, b) { return (b.at || '').localeCompare(a.at || ''); })[0];
      var col = FAM[m.member] || look.accent2;
      var f = h('div', {'class': 'hud-pf'}, [K.sigil(m.name, 34, col), h('b', {text: m.name}), h('span', {'class': 'hud-small', text: 'lvl ' + Math.max(1, Math.round(Math.log2(1 + +m.tasks) * 3))})]);
      var bar = el('svg', {viewBox: '0 0 100 6', preserveAspectRatio: 'none', 'class': 'hud-xp'}, [el('rect', {width: 100, height: 6, rx: 3, fill: look.line}),
        el('rect', {width: Math.max(2, 100 * m.tasks / max), height: 6, rx: 3, fill: col})]);
      f.appendChild(bar);
      if (last) f.appendChild(h('div', {'class': 'hud-quest', text: last.role + ': ' + (last.task + ' ' + ((L.byTask[last.task] || {}).title || '')).slice(0, 46)}));
      wrap.appendChild(f);
    });
    box.appendChild(wrap);
    box.appendChild(h('div', {'class': 'hud-cap', text: 'party · SVG (no GPU)'}));
  };

  K.laps = function (L, look, box) {  // each day is a lap; the line is how many tasks each cloud AI touched that day
    var cv = h('canvas', {width: 300, height: 180, 'class': 'hud-widget', role: 'img', 'aria-label': 'Laps: tasks touched per day by each cloud AI'});
    box.appendChild(cv);
    box.appendChild(h('div', {'class': 'hud-cap', text: 'laps · Canvas 2D (no GPU)'}));
    var g = cv.getContext('2d');
    var days = Array.from(new Set(L.contributions.map(function (c) { return (c.at || '').slice(0, 10); }).filter(Boolean))).sort().slice(-14);
    var lines = ['claude', 'chatgpt', 'gemini'].map(function (m) {
      return {m: m, v: days.map(function (d) { var s = {}; L.contributions.forEach(function (c) { if (c.member === m && (c.at || '').slice(0, 10) === d) s[c.task] = 1; }); return Object.keys(s).length; })};
    });
    var max = Math.max.apply(null, [1].concat.apply([1], lines.map(function (l) { return l.v; })));
    g.fillStyle = look.bg; g.fillRect(0, 0, 300, 180);
    var x0 = 26, y0 = 160, W = 264, H = 140;
    g.strokeStyle = look.line; g.font = '11px ' + look.font; g.fillStyle = look.muted;
    days.forEach(function (d, i) {
      var x = x0 + W * i / Math.max(1, days.length - 1);
      g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y0 - H); g.stroke();
      if (i % 3 === 0) g.fillText('L' + (i + 1), x - 6, y0 + 14);
    });
    // chequered flag on the last lap, drawn as squares
    for (var fy = 0; fy < 4; fy++) for (var fx = 0; fx < 3; fx++) { g.fillStyle = (fx + fy) % 2 ? look.ink : look.bg; g.fillRect(x0 + W - 9 + fx * 4, y0 - H - 18 + fy * 4, 4, 4); }
    lines.forEach(function (l) {
      g.strokeStyle = FAM[l.m]; g.lineWidth = 2.5; g.beginPath();
      l.v.forEach(function (v, i) { var x = x0 + W * i / Math.max(1, days.length - 1), y = y0 - H * v / max; if (i) g.lineTo(x, y); else g.moveTo(x, y); });
      g.stroke();
      var lv = l.v[l.v.length - 1], ly = y0 - H * lv / max;
      g.fillStyle = FAM[l.m]; g.fillRect(x0 + W - 4, ly - 4, 8, 8);
    });
  };

  K.minimap = function (L, look, box, gpu) {  // every task a tile: hue = the cloud AI with most of it, brightness = members
    var ts = L.tasks.filter(function (t) { return t.kind !== 'post'; });
    var n = Math.ceil(Math.sqrt(ts.length)), size = 220, cell = size / n;
    var cv = h('canvas', {width: size, height: size, 'class': 'hud-widget', role: 'img', 'aria-label': 'Minimap: ' + ts.length + ' tasks'});
    box.appendChild(cv);
    var counts = {};
    L.contributions.forEach(function (c) { var k = c.task; (counts[k] = counts[k] || {})[c.member] = (counts[k][c.member] || 0) + 1; });
    var tiles = ts.map(function (t, i) {
      var cc = counts[t.task] || {}, best = ['claude', 'chatgpt', 'gemini'].sort(function (a, b) { return (cc[b] || 0) - (cc[a] || 0); })[0];
      var col = (cc[best] ? FAM[best] : look.muted), lit = Math.min(1, 0.3 + (+t.n_members || 1) / 5);
      return {x: (i % n) * cell, y: Math.floor(i / n) * cell, col: col, lit: lit};
    });
    var gl = gpu && gl2(cv);
    box.appendChild(h('div', {'class': 'hud-cap', text: (gl ? 'minimap · WebGL2' : 'minimap · Canvas 2D (no GPU)') + ' · ' + ts.length + ' tasks'}));
    if (!gl) {
      var g = cv.getContext('2d');
      g.fillStyle = look.bg; g.fillRect(0, 0, size, size);
      tiles.forEach(function (t) { g.globalAlpha = t.lit; g.fillStyle = t.col; g.fillRect(t.x + 0.5, t.y + 0.5, Math.max(1, cell - 1), Math.max(1, cell - 1)); });
      g.globalAlpha = 1; g.strokeStyle = look.accent; g.strokeRect(1, 1, size - 2, size - 2);
      return;
    }
    // WebGL2: one point sprite per tile, a pulse that travels across the map in reading order
    var vs = '#version 300 es\nin vec2 p;in vec4 c;uniform float s;uniform float t;out vec4 vc;void main(){gl_Position=vec4(p,0,1);gl_PointSize=s;float k=float(gl_VertexID);float pulse=.25*exp(-abs(mod(t*60.-k,' + (tiles.length + 40) + '.)) / 6.);vc=vec4(c.rgb+pulse,c.a);}';
    var fs = '#version 300 es\nprecision mediump float;in vec4 vc;out vec4 o;void main(){vec2 q=abs(gl_PointCoord*2.-1.);if(max(q.x,q.y)>.86)discard;o=vc;}';
    var pr = gl.createProgram();
    [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].forEach(function (x) { var s = gl.createShader(x[0]); gl.shaderSource(s, x[1]); gl.compileShader(s); gl.attachShader(pr, s); });
    gl.linkProgram(pr);
    var d = [];
    tiles.forEach(function (t) {
      var v = parseInt((t.col || '#888888').slice(1), 16);
      d.push((t.x + cell / 2) / size * 2 - 1, 1 - (t.y + cell / 2) / size * 2, (v >> 16 & 255) / 255 * t.lit, (v >> 8 & 255) / 255 * t.lit, (v & 255) / 255 * t.lit, 1);
    });
    var b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.STATIC_DRAW);
    var lp = gl.getAttribLocation(pr, 'p'), lc = gl.getAttribLocation(pr, 'c');
    var t0 = performance.now();
    function frame(now) {
      gl.viewport(0, 0, size, size); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      gl.useProgram(pr); gl.bindBuffer(gl.ARRAY_BUFFER, b);
      gl.enableVertexAttribArray(lp); gl.vertexAttribPointer(lp, 2, gl.FLOAT, false, 24, 0);
      gl.enableVertexAttribArray(lc); gl.vertexAttribPointer(lc, 4, gl.FLOAT, false, 24, 8);
      gl.uniform1f(gl.getUniformLocation(pr, 's'), Math.max(1, cell)); gl.uniform1f(gl.getUniformLocation(pr, 't'), reduce ? 0 : (now - t0) / 1000);
      gl.drawArrays(gl.POINTS, 0, tiles.length);
      if (!reduce && document.body.contains(cv)) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  };

  // ---------------------------------------------------------------- sound: tasteful, off until switched on
  var audio = null, soundOn = false;
  K.cue = function (kind) {
    if (!soundOn) return;
    try {
      audio = audio || new (window.AudioContext || window.webkitAudioContext)();
      var o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime;
      var f = {ping: [880, 1320], chime: [660, 990], tick: [1200, 1200], click: [300, 180]}[kind] || [600, 600];
      o.type = kind === 'click' ? 'square' : 'sine';
      o.frequency.setValueAtTime(f[0], t); o.frequency.exponentialRampToValueAtTime(f[1], t + 0.12);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(0.06, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.18);
      o.connect(g); g.connect(audio.destination); o.start(t); o.stop(t + 0.2);
    } catch (e) { /* sound is optional */ }
  };

  // ---------------------------------------------------------------- applying a look to the whole page
  var L, api, current = null;
  function apply(id) {
    var look = (window.HUD_LOOKS || []).filter(function (x) { return x.look === id; })[0];
    document.documentElement.setAttribute('data-hud', look ? look.look : 'plain');
    window.LEDGER_CELL = look ? function (o) { return K.cell(look.cell, o); } : null;
    var r = document.documentElement.style;
    ['bg', 'panel', 'ink', 'muted', 'line'].forEach(function (k) { if (look) r.setProperty('--' + k, look[k]); else r.removeProperty('--' + k); });
    if (look) { r.setProperty('--hud-accent', look.accent); r.setProperty('--hud-accent2', look.accent2); r.setProperty('--hud-font', look.font); }
    current = look;
    var usage = document.getElementById('usage');
    if (!look) { api.usage(); api.grid(); bar(); return; }
    usage.textContent = '';
    usage.className = 'usage hud-usage';
    var gauges = h('div', {'class': 'hud-gauges'});
    L.members.filter(function (m) { return m.kind === 'cloud-ai'; }).forEach(function (m) {
      var tile = h('div', {'class': 'hud-tile', tabindex: '0', 'aria-label': m.name}, [K.gauge[look.gauge](series(L, m.member), look, m.name, FAM[m.member])]);
      usage.appendChild(tile);
      gauges.appendChild(tile);
      K.frameOver(tile, look);
    });
    usage.appendChild(gauges);
    var wbox = h('div', {'class': 'hud-tile hud-wbox'});
    usage.appendChild(wbox);
    var gpu = look.renderer === 'webgl2';
    ({radar: K.radar, party: K.party, laps: K.laps, minimap: K.minimap})[look.widget](L, look, wbox, gpu);
    K.frameOver(wbox, look);
    var side = document.getElementById('side');
    if (!side.querySelector('.hud-frame')) K.frameOver(side, look);
    else side.querySelector('.hud-frame').remove(), K.frameOver(side, look);
    api.grid();
    K.cue(look.sound);
    bar();
  }
  function bar() {
    var b = document.getElementById('hudbar');
    if (!b) {
      b = h('div', {id: 'hudbar', role: 'toolbar', 'aria-label': 'HUD look'});
      document.querySelector('.top').appendChild(b);
    }
    b.textContent = '';
    [{look: 'plain', name: 'Plain'}].concat(window.HUD_LOOKS || []).forEach(function (x, i) {
      var btn = h('button', {type: 'button', 'aria-pressed': String((current ? current.look : 'plain') === x.look), title: x.genre ? x.genre + ' · ' + (x.renderer === 'webgl2' ? 'GPU, falls back to Canvas 2D' : 'no GPU') + ' (key ' + i + ')' : 'the plain ledger (key 0)', text: x.name});
      btn.addEventListener('click', function () { apply(x.look); });
      b.appendChild(btn);
    });
    var snd = h('button', {type: 'button', 'aria-pressed': String(soundOn), title: 'sound (off until you turn it on)', text: soundOn ? 'Sound on' : 'Sound off'});
    snd.addEventListener('click', function () { soundOn = !soundOn; bar(); K.cue('tick'); });
    b.appendChild(snd);
  }
  window.HUDKIT = K;
  window.LEDGER_AFTER = function (data, a) {
    L = data; api = a;
    document.addEventListener('keydown', function (e) {
      if (e.target.tagName === 'INPUT' || e.altKey || e.ctrlKey || e.metaKey) return;
      var i = +e.key;
      if (e.key >= '0' && e.key <= '4') apply(i ? window.HUD_LOOKS[i - 1].look : 'plain');
    });
    apply(qs.get('hud') || 'bridge');
  };
})();
