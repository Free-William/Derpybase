// ---- GPU layer: WebGL2 for the look and feel (SDF dots with shadows and glow, pulsing ribbons, halos). ----
// Positions arrive in device pixels. Falls back to canvas 2D with the same calls when WebGL2 is missing.
const GPU = (() => {
  const DOT = 12, RIB = 10, HALO = 10;   // floats per dot instance / ribbon vertex / halo instance
  function make(canvas) {
    const gl = canvas.getContext('webgl2', { premultipliedAlpha: true, antialias: true, alpha: true });
    if (!gl || new URLSearchParams(location.hash.slice(1)).get('gpu') === '0') return fallback(canvas);
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    const prog = (v, f) => { const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, v)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, f)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p)); return p; };
    const H = '#version 300 es\nprecision highp float;\n';
    // dots: x,y,r,flags | r,g,b,a | lit,glow,pulse,unused
    const pDot = prog(H + `layout(location=0) in vec2 q;layout(location=1) in vec4 pr;layout(location=2) in vec4 col;layout(location=3) in vec4 lg;
uniform vec2 res;out vec2 vq;out vec4 vc;out vec4 vl;out float vr;out float vf;
void main(){float pad=pr.z*2.6+6.0;vq=q*pad;vc=col;vl=lg;vr=pr.z;vf=pr.w;vec2 p=pr.xy+vq;gl_Position=vec4(p/res*2.0-1.0,0,1);gl_Position.y=-gl_Position.y;}`,
      H + `in vec2 vq;in vec4 vc;in vec4 vl;in float vr;in float vf;uniform vec2 so;uniform float dark;uniform int skin;out vec4 o;
vec4 over(vec4 t,vec4 b){return t+b*(1.0-t.a);}
void main(){float r=max(vr,0.6);float d=length(vq);float aa=0.9;
float lit=mix(0.16,1.0,vl.x);
float hollow=mod(vf,2.0);float ring=mod(floor(vf/2.0),2.0);
float body=1.0-smoothstep(r-aa,r+aa,d);
if(hollow>0.5){body*=smoothstep(r*0.5-aa,r*0.5+aa,d);}
float rg=0.0;if(ring>0.5){float rr=r+2.2+r*0.25;rg=1.0-smoothstep(0.7,1.5,abs(d-rr));}
float sd=length(vq-so*(1.0+r*0.12))-r;float shad=(1.0-smoothstep(-r*0.4,r*0.7+2.5,sd))*mix(0.22,0.5,dark)*lit*vc.a;
float g=exp(-pow(max(d-r,0.0)/(r*0.8+2.0),2.0))*vl.y*(1.0-body);
float pu=vl.z>0.0?(1.0-smoothstep(0.0,2.0,abs(d-(r+vl.z*r*2.5))))*(1.0-vl.z):0.0;
vec3 c=vc.rgb;float lum=dot(c,vec3(.299,.587,.114));c=mix(vec3(lum)*(dark>0.5?0.55:1.0)+(dark>0.5?0.0:0.35),c,vl.x*0.85+0.15);
float hl=clamp(dot(vq/max(d,0.001),vec2(-0.55,-0.83)),0.0,1.0)*smoothstep(0.2*r,r,d);c=mix(c,vec3(1.0),0.22*hl);
c*=mix(1.0,0.8,smoothstep(r*0.55,r,d));
float a=vc.a*lit;
if(skin==1){ // meat: marbled, wet
  vec2 p=vq/r; float n=sin(p.x*7.0+sin(p.y*5.0+vr)*2.0)+sin(p.y*9.0-p.x*3.0);
  float fat=smoothstep(1.1,1.6,n); vec3 raw=mix(vc.rgb,vec3(.62,.12,.14),.38);
  c=mix(raw,vec3(.98,.88,.86),fat*.55); c*=mix(1.0,.72,smoothstep(.5,1.0,d/r));
  float spec=pow(clamp(1.0-length(p-vec2(-.35,-.4))*1.6,0.0,1.0),3.0); c+=spec*.45;
}else if(skin==2){ // pasta: ravioli, crimped dough with the data colour as filling
  vec2 p=vq/r; float ang=atan(p.y,p.x); float sq=max(abs(p.x),abs(p.y))*0.86+length(p)*0.18; float crimp=0.08*sin(ang*18.0);
  float edge=1.0-smoothstep(1.0+crimp-0.06,1.0+crimp+0.04,sq*1.08); body=edge*(hollow>0.5?0.0:1.0)+body*(hollow>0.5?1.0:0.0);
  float fill=1.0-smoothstep(.48,.62,sq); vec3 dough=vec3(.96,.82,.48)*(0.9+0.1*sin(p.x*40.0)*sin(p.y*40.0));
  c=mix(dough,vc.rgb*0.92,fill); c*=mix(1.0,.8,smoothstep(.7,1.0,sq)); c+=0.12*pow(clamp(1.0-length(p-vec2(-.3,-.35)),0.0,1.0),4.0);
}else if(skin==3){ // paper: an origami pyramid, four lit facets, crisp edges
  vec2 p=vq/max(d,0.001); float f=step(0.0,p.x)+2.0*step(0.0,p.y); float sh=f<0.5?1.12:f<1.5?0.96:f<2.5?1.0:0.82;
  float sq=max(abs(vq.x),abs(vq.y)); body=(1.0-smoothstep(r*.92-aa,r*.92+aa,sq))*(hollow>0.5?smoothstep(r*.45,r*.45+aa,sq):1.0);
  c=vc.rgb*sh; c=mix(c,vec3(1.0),0.06*(1.0-step(0.02*r,abs(abs(vq.x)-abs(vq.y)))));
  sd=max(abs(vq.x-so.x*1.8),abs(vq.y-so.y*1.8))-r*.92; shad=(1.0-smoothstep(-1.0,2.0,sd))*0.28*lit*vc.a; g*=0.0;
}
vec4 res=vec4(0.0,0.0,0.0,shad*(1.0-body));
res=over(vec4(vc.rgb*g*0.55*a,g*0.55*a),res);
res=over(vec4(vc.rgb*rg*a,rg*a),res);
res=over(vec4(vc.rgb*pu*0.8,pu*0.8),res);
res=over(vec4(c*body*a,body*a),res);
o=res;}`);
    // ribbons: x,y,u(px along),v(-1..1) | r,g,b,a | speed,dash
    const pRib = prog(H + `layout(location=0) in vec4 p;layout(location=1) in vec4 col;layout(location=2) in vec2 ex;uniform vec2 res;out vec2 uv;out vec4 vc;out vec2 vx;
void main(){uv=p.zw;vc=col;vx=ex;gl_Position=vec4(p.xy/res*2.0-1.0,0,1);gl_Position.y=-gl_Position.y;}`,
      H + `in vec2 uv;in vec4 vc;in vec2 vx;uniform float time;uniform float dpr;uniform int skin;out vec4 o;
void main(){float e=1.0-smoothstep(0.35,1.0,abs(uv.y));float core=1.0-smoothstep(0.0,0.45,abs(uv.y));
float ph=fract(uv.x/(46.0*dpr)-time*vx.x);float pulse=smoothstep(0.78,0.97,ph)*(1.0-smoothstep(0.97,1.0,ph));
float a=vc.a*(e*0.55+core*0.25+pulse*0.9*e);vec3 col=vc.rgb;
if(skin==1){ // meat: sausage links
  float link=fract(uv.x/(26.0*dpr)-time*vx.x*0.3); float pinch=0.55+0.45*sin(link*3.14159);
  float body=1.0-smoothstep(pinch-0.15,pinch,abs(uv.y)); col=mix(vec3(.55,.22,.16),vc.rgb,.35)*(1.0-0.35*uv.y*uv.y)+0.25*smoothstep(.6,.9,1.0-abs(uv.y+.4))*body;
  a=vc.a*1.6*body;
}else if(skin==2){ // pasta: spaghetti strands
  float w=0.0; for(int k=0;k<4;k++){float off=-0.66+0.44*float(k)+0.12*sin(uv.x/(17.0*dpr)+float(k)*1.7-time*vx.x*0.8); w=max(w,1.0-smoothstep(0.05,0.13,abs(uv.y-off)));}
  col=vec3(.97,.83,.45)*(0.85+0.15*w); a=vc.a*1.8*w;
}else if(skin==3){ // paper: a folded strip, creases every few millimetres
  float seg=floor(uv.x/(14.0*dpr)-time*vx.x*0.5); float sh=mod(seg,2.0)<1.0?1.0:0.82; float body=1.0-smoothstep(0.82,0.9,abs(uv.y));
  col=mix(vec3(.97,.95,.9),vc.rgb,.55)*sh; a=vc.a*1.7*body;
}
if(vx.y>0.5){a*=step(0.45,fract(uv.x/(9.0*dpr)-time*vx.x*3.0));}
o=vec4(col*a,a);}`);
    // halos: x,y,rx,ry | r,g,b,a | mode(0 pool,1 ring,2 rect),soft
    const pHalo = prog(H + `layout(location=0) in vec2 q;layout(location=1) in vec4 pr;layout(location=2) in vec4 col;layout(location=3) in vec2 md;uniform vec2 res;out vec2 vq;out vec4 vc;out vec2 vm;
void main(){vm=md;vc=col;float k=md.x>1.5?1.0:1.6;vq=q*k;vec2 p=pr.xy+q*k*pr.zw;gl_Position=vec4(p/res*2.0-1.0,0,1);gl_Position.y=-gl_Position.y;}`,
      H + `in vec2 vq;in vec4 vc;in vec2 vm;out vec4 o;
void main(){float e=length(vq);float a;
if(vm.x<0.5){a=exp(-e*e*vm.y);}else if(vm.x<1.5){a=exp(-pow((e-1.0)*vm.y,2.0));}else{vec2 d=abs(vq);a=(1.0-smoothstep(1.0-0.02*vm.y,1.0,d.x))*(1.0-smoothstep(1.0-0.02*vm.y,1.0,d.y));}
a*=vc.a;o=vec4(vc.rgb*a,a);}`);
    const quad = new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]);
    const qb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, qb); gl.bufferData(gl.ARRAY_BUFFER, quad, gl.STATIC_DRAW);
    const inst = (p, stride, layout) => {
      const vao = gl.createVertexArray(); gl.bindVertexArray(vao);
      gl.bindBuffer(gl.ARRAY_BUFFER, qb); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
      let off = 0; layout.forEach((n, i) => { gl.enableVertexAttribArray(i + 1); gl.vertexAttribPointer(i + 1, n, gl.FLOAT, false, stride * 4, off * 4); gl.vertexAttribDivisor(i + 1, 1); off += n; });
      gl.bindVertexArray(null); return { vao, b, p };
    };
    const D = inst(pDot, DOT, [4, 4, 4]), Hh = inst(pHalo, HALO, [4, 4, 2]);
    const Rv = gl.createVertexArray(); gl.bindVertexArray(Rv); const rb = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, rb);
    [4, 4, 2].reduce((off, n, i) => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, n, gl.FLOAT, false, RIB * 4, off * 4); return off + n; }, 0);
    gl.bindVertexArray(null);
    const U = (p, n) => gl.getUniformLocation(p, n);
    let W = 1, Hgt = 1, dpr = 1, skin = 0;
    return {
      kind: 'webgl2', DOT, RIB, HALO, setSkin(k) { skin = k; },
      resize(w, h, d) { dpr = d; W = canvas.width = Math.round(w * d); Hgt = canvas.height = Math.round(h * d); gl.viewport(0, 0, W, Hgt); },
      begin() { gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); },
      halos(arr, n) { if (!n) return; gl.useProgram(pHalo); gl.uniform2f(U(pHalo, 'res'), W, Hgt); gl.bindVertexArray(Hh.vao); gl.bindBuffer(gl.ARRAY_BUFFER, Hh.b); gl.bufferData(gl.ARRAY_BUFFER, arr.subarray(0, n * HALO), gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); },
      ribbons(arr, nv, time) { if (!nv) return; gl.useProgram(pRib); gl.uniform2f(U(pRib, 'res'), W, Hgt); gl.uniform1f(U(pRib, 'time'), time); gl.uniform1f(U(pRib, 'dpr'), dpr); gl.uniform1i(U(pRib, 'skin'), skin); gl.bindVertexArray(Rv); gl.bindBuffer(gl.ARRAY_BUFFER, rb); gl.bufferData(gl.ARRAY_BUFFER, arr.subarray(0, nv * RIB), gl.DYNAMIC_DRAW); gl.drawArrays(gl.TRIANGLES, 0, nv); },
      dots(arr, n, dark) { if (!n) return; gl.useProgram(pDot); gl.uniform2f(U(pDot, 'res'), W, Hgt); gl.uniform2f(U(pDot, 'so'), 1.2 * dpr, 2.0 * dpr); gl.uniform1f(U(pDot, 'dark'), dark ? 1 : 0); gl.uniform1i(U(pDot, 'skin'), skin); gl.bindVertexArray(D.vao); gl.bindBuffer(gl.ARRAY_BUFFER, D.b); gl.bufferData(gl.ARRAY_BUFFER, arr.subarray(0, n * DOT), gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); },
    };
  }
  function fallback(canvas) {          // same calls, canvas 2D, no glow or pulses
    const c = canvas.getContext('2d'); let W = 1, Hgt = 1;
    const rgba = (a, i) => `rgba(${a[i] * 255 | 0},${a[i + 1] * 255 | 0},${a[i + 2] * 255 | 0},${a[i + 3]})`;
    return {
      kind: 'canvas2d', DOT, RIB, HALO, setSkin() { },
      resize(w, h, d) { W = canvas.width = Math.round(w * d); Hgt = canvas.height = Math.round(h * d); },
      begin() { c.clearRect(0, 0, W, Hgt); },
      halos(a, n) { for (let i = 0; i < n; i++) { const o = i * HALO; if (a[o + 8] !== 0) continue; c.fillStyle = rgba(a, o + 4).replace(/[\d.]+\)$/, a[o + 7] * 0.35 + ')'); c.beginPath(); c.ellipse(a[o], a[o + 1], a[o + 2], a[o + 3], 0, 0, 7); c.fill(); } },
      ribbons(a, nv) { for (let i = 0; i < nv; i += 3) { const o = i * RIB; c.fillStyle = rgba(a, o + 4).replace(/[\d.]+\)$/, a[o + 7] * 0.6 + ')'); c.beginPath(); c.moveTo(a[o], a[o + 1]); c.lineTo(a[o + RIB], a[o + RIB + 1]); c.lineTo(a[o + 2 * RIB], a[o + 2 * RIB + 1]); c.fill(); } },
      dots(a, n) { for (let i = 0; i < n; i++) { const o = i * DOT; const lit = 0.16 + 0.84 * a[o + 8]; c.globalAlpha = a[o + 7] * lit; c.beginPath(); c.arc(a[o], a[o + 1], Math.max(a[o + 2], .6), 0, 7); if (a[o + 3] % 2) { c.strokeStyle = rgba(a, o + 4); c.lineWidth = a[o + 2] * .5; c.stroke(); } else { c.fillStyle = rgba(a, o + 4); c.fill(); } } c.globalAlpha = 1; },
    };
  }
  return { make, fallback };
})();
