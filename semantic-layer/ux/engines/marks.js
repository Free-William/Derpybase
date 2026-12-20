// SPDX-License-Identifier: Apache-2.0
// One shared WebGL2 pass. Only the decorative pixels travel through it.
// The original SVG owns the data colours, labels, keyboard and pointer targets.
(function () {
  'use strict';
  if (typeof document === 'undefined') return;
  const rows = window.DERPY_ENGINE_ROWS?.effects || [];
  const preview = new URLSearchParams(location.search).get('markTake') === 'chatgpt' ? 'chatgpt' : 'codex';
  const quiet = matchMedia('(prefers-reduced-motion: reduce)');
  const contrast = matchMedia('(forced-colors: active), (prefers-contrast: more)');
  const selector = 'rect.mk,circle.mk,path.mk,path.comboline,rect[data-dv],circle[data-dv],line.dv-seg,path.dv-area,path.fl-link,rect.fl-node';
  const vertex = `#version 300 es
    void main(){
      vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2);
      gl_Position = vec4(p*2.-1.,0.,1.);
    }`;
  const fragment = `#version 300 es
    precision highp float;
    uniform sampler2D maskTex;
    uniform vec4 strength;
    uniform float radius;
    uniform bool echo;
    out vec4 pixel;
    void main(){
      vec2 stepUV = 1./vec2(textureSize(maskTex,0));
      vec2 uv = gl_FragCoord.xy*stepUV;
      vec2 d = stepUV*radius;
      vec4 here = texture(maskTex,uv);
      float a = here.a;
      float upper = texture(maskTex,uv+vec2(-d.x,d.y)*.5).a;
      float lower = texture(maskTex,uv+vec2(d.x,-d.y)*.5).a;
      float blur = 0.;
      for(int i=0;i<8;i++){
        float angle = float(i)*.785398;
        vec2 offset = vec2(cos(angle),sin(angle))*d;
        blur += (texture(maskTex,uv+offset).a +
                 2.*texture(maskTex,uv+offset*.45).a)/24.;
      }
      float shine = a*(1.-upper)*strength.x + here.g*strength.w;
      float dark = a*(1.-lower)*strength.y;
      float halo = (1.-a)*strength.z*blur;
      if (echo) {
        // Offset silhouette, with an unpainted gap between it and the mark.
        float gap = texture(maskTex,uv-vec2(d.x,-d.y)*.55).a;
        float rim = texture(maskTex,uv-vec2(d.x,-d.y)).a;
        halo = (1.-a)*max(0.,rim-gap)*strength.z;
        shine = a*(1.-lower)*strength.x + here.g*strength.w;
        dark = a*(1.-upper)*strength.y;
      }
      vec3 ink = mix(vec3(.04,.13,.23),vec3(.12,.83,1.),step(4.,radius));
      float opacity = min(.66,shine+dark+halo);
      pixel = vec4((vec3(shine)+ink*halo)/max(.001,shine+dark+halo),opacity);
    }`;

  let gpu;
  function init() {
    const gl = document.createElement('canvas').getContext('webgl2', {antialias:false, premultipliedAlpha:false});
    if (!gl) return null;
    const program = gl.createProgram();
    for (const [type, source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]) {
      const s = gl.createShader(type);
      gl.shaderSource(s,source); gl.compileShader(s);
      if (!gl.getShaderParameter(s,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(program,s); gl.deleteShader(s);
    }
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    for (const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
    gl.canvas.addEventListener('webglcontextlost', () => { gpu = null; clearAll(); });
    return {gl, program};
  }

  // Red records coverage via alpha. Green is the specular spot inside a bubble.
  function shape(ctx, node) {
    const n = key => +node.getAttribute(key);
    const style = getComputedStyle(node);
    if (style.display === 'none' || style.visibility === 'hidden' || +style.opacity === 0) return;
    const line = node.localName === 'line' || style.fill === 'none';
    const path = new Path2D(node.getAttribute('d') || '');
    ctx.fillStyle = ctx.strokeStyle = 'red';
    if (node.localName === 'rect') {
      path.roundRect(n('x'),n('y'),n('width'),n('height'),n('rx'));
    } else if (node.localName === 'circle') {
      const r = n('r'), x = n('cx'), y = n('cy');
      if (!r || style.fill === 'rgb(255, 255, 255)') return;
      path.arc(x,y,r,0,Math.PI*2);
      const spot = ctx.createRadialGradient(x-r*.32,y-r*.36,0,x-r*.32,y-r*.36,r*.78);
      spot.addColorStop(0,'yellow'); spot.addColorStop(1,'red'); ctx.fillStyle = spot;
    } else if (node.localName === 'line') {
      path.moveTo(n('x1'),n('y1')); path.lineTo(n('x2'),n('y2'));
    }
    if (line) {
      ctx.lineWidth = parseFloat(style.strokeWidth);
      ctx.setLineDash((node.getAttribute('stroke-dasharray') || '').split(/[ ,]+/).map(Number));
      ctx.stroke(path);
    } else ctx.fill(path);
  }

  function paint(svg, row, nodes) {
    const {width:w,height:h} = svg.viewBox.baseVal;
    if (!(w>0 && h>0) || w*h>4000000 || nodes.length>5000) return;
    if (gpu === undefined) { gpu = null; gpu = init(); }
    if (!gpu || gpu.gl.isContextLost()) return;
    const {gl,program} = gpu;
    const canvas = document.createElement('canvas');
    canvas.width = Math.ceil(w); canvas.height = Math.ceil(h);
    const ctx = canvas.getContext('2d');
    for (const node of nodes) shape(ctx,node);
    gl.canvas.width = canvas.width; gl.canvas.height = canvas.height;
    gl.viewport(0,0,canvas.width,canvas.height);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,canvas);
    gl.uniform4f(gl.getUniformLocation(program,'strength'),+row.light,+row.shade,+row.halo,+row.glint);
    gl.uniform1f(gl.getUniformLocation(program,'radius'),+row.radius);
    gl.uniform1i(gl.getUniformLocation(program,'echo'),['contour','comet'].includes(row.effect));
    gl.drawArrays(gl.TRIANGLES,0,3);
    if (gl.getError() !== gl.NO_ERROR || gl.isContextLost()) return;
    ctx.clearRect(0,0,w,h); ctx.drawImage(gl.canvas,0,0);
    // Leave the text and a small margin completely free of decoration.
    const inverse = svg.getScreenCTM().inverse();
    for (const label of svg.querySelectorAll('text')) {
      const box = label.getBoundingClientRect();
      const a = new DOMPoint(box.left,box.top).matrixTransform(inverse);
      const b = new DOMPoint(box.right,box.bottom).matrixTransform(inverse);
      ctx.clearRect(a.x-1,a.y-1,b.x-a.x+2,b.y-a.y+2);
    }
    const layer = document.createElementNS(svg.namespaceURI,'foreignObject');
    layer.setAttribute('width',w); layer.setAttribute('height',h);
    layer.setAttribute('aria-hidden','true'); layer.style.pointerEvents = 'none';
    layer.dataset.markFx = row.effect;
    canvas.style.cssText = 'display:block;width:100%;height:100%;pointer-events:none';
    layer.append(canvas); svg.append(layer);
    if (+row.trail_ms && !calm() && canvas.animate) {
      // One sweep, then release the extra bitmap. The mask trails behind its leading edge.
      const trail = canvas.cloneNode();
      const t = trail.getContext('2d');
      t.drawImage(canvas,0,0);
      t.globalCompositeOperation = 'source-in';
      t.fillStyle = '#b7faff'; t.fillRect(0,0,w,h);
      trail.style.cssText += ';position:absolute;inset:0;mask-image:linear-gradient(90deg,transparent 34%,#0004 46%,black 50%,transparent 51%);mask-size:320% 100%';
      layer.append(trail);
      const sweep = trail.animate([{maskPosition:'100% 0'},{maskPosition:'0% 0'}],{duration:+row.trail_ms});
      sweep.onfinish = sweep.oncancel = () => trail.remove();
    }
  }

  // Reveal a second translucent copy locally. Only its aperture moves.
  function pulse(event) {
    const mark = event.target.closest?.(selector);
    const svg = mark?.ownerSVGElement;
    const layer = svg?.querySelector('[data-mark-fx]');
    if (!layer || calm() || contrast.matches || !layer.animate) return;
    const row = rows.find(r => r.effect === layer.dataset.markFx);
    if (!(+row?.pulse_ms > 0)) return;
    const rect = mark.getBoundingClientRect();
    const point = event.type === 'focusin'
      ? new DOMPoint(rect.left+rect.width/2,rect.top+rect.height/2)
      : new DOMPoint(event.clientX,event.clientY);
    const pos = point.matrixTransform(svg.getScreenCTM().inverse());
    const base = layer.firstChild, flash = base.cloneNode();
    const ctx = flash.getContext('2d');
    if (!ctx) return;
    stopExtras(layer);
    ctx.drawImage(base,0,0);
    flash.style.cssText += ';position:absolute;inset:0';
    const frame = (scale,opacity) => ({
      clipPath:'circle('+scale*row.reach_px+'px at '+pos.x+'px '+pos.y+'px)', opacity
    });
    const animation = flash.animate([frame(0,0),frame(1,+row.peak),
      frame(+row.rebound,+row.peak/2),frame(1,0)],{duration:+row.pulse_ms,easing:'ease-out'});
    animation.onfinish = animation.oncancel = () => flash.remove();
    layer.append(flash);
  }
  for (const type of ['pointerover','focusin']) document.addEventListener(type,pulse,true);
  function stopExtras(root) {
    root.querySelectorAll('[data-mark-fx] canvas + canvas').forEach(c => {
      c.getAnimations().forEach(a => a.cancel()); c.remove();
    });
  }
  const pending = new WeakMap();
  function clear(svg) {
    pending.delete(svg);
    svg.querySelector('[data-mark-fx]')?.remove();
  }
  function calm() {
    return quiet.matches || (document.body.hasAttribute('data-calm') && document.body.dataset.calm !== '0') || document.body.classList.contains('feel-calm');
  }
  function stopMotion() {
    if (calm()) stopExtras(document);
  }
  quiet.addEventListener('change',stopMotion);
  function watchMotion() {
    new MutationObserver(stopMotion).observe(document.body,{attributes:true,attributeFilter:['data-calm','class']});
  }
  if (document.body) watchMotion();
  else document.addEventListener('DOMContentLoaded',watchMotion,{once:true});
  function clearAll() { document.querySelectorAll('[data-mark-fx]').forEach(x => x.remove()); }
  contrast.addEventListener('change',clearAll);
  function draw(svg, look, take = document.body.dataset.markTake || preview) {
    if (!svg?.viewBox || svg.classList.contains('dv-mini')) return;
    clear(svg);
    const row = rows.find(r => r.look === (look || document.body.dataset.look || 'desk') && r.take === take);
    if (!row || contrast.matches) return;
    const token = {};
    pending.set(svg,token);
    // Wait for the entrance so the decoration never reveals a mark early.
    requestAnimationFrame(async () => {
      try {
        const nodes = [...svg.querySelectorAll(selector)];
        if (!nodes.length || pending.get(svg)!==token) return;
        const animations = svg.getAnimations({subtree:true}).filter(a => a.effect.getComputedTiming().endTime < Infinity);
        await Promise.allSettled(animations.map(a => a.finished));
        if (svg.isConnected && pending.get(svg)===token && !contrast.matches) paint(svg,row,nodes);
      } catch (_) { if (pending.get(svg)===token) clear(svg); }
    });
  }
  window.DERPY_MARKS = {draw,clear};
})();
