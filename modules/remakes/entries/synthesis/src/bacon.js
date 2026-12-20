// ---- Bacon: Gemini/Antigravity's round 2 Meat background shader (entries/gemini/r2/meat), ported as a shared skin layer.
// The GLSL below is Gemini's (domain-warped fBM marbling, myofibril fibres, wet sheen under the pointer); Claude only wrapped it
// so any piece can put it behind its marks. Calm or reduced motion freezes it. Will picked it 2026-12-20 ("genuinely funny").
const Bacon = (() => {
  let gl, prog, cv, on = false, ptr = [.5, .5], t0 = performance.now();
  const VS = '#version 300 es\nin vec2 p;out vec2 vUv;void main(){vUv=p*.5+.5;gl_Position=vec4(p,0,1);}';
  const FS = `#version 300 es
precision highp float;in vec2 vUv;uniform vec2 uRes;uniform float uPhase;uniform float uCalm;uniform vec2 uPointer;out vec4 oCol;
float hash(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.0-2.0*f);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x),u.y);}
float fbm(vec2 p){float v=0.0,a=0.5;mat2 rot=mat2(0.8,0.6,-0.6,0.8);for(int i=0;i<4;i++){v+=a*noise(p);p=rot*p*2.03+vec2(1.7,9.2);a*=0.5;}return v;}
void main(){vec2 aspect=vec2(uRes.x/max(1.0,uRes.y),1.0);vec2 uv=vUv;vec2 p=uv*aspect;vec2 ptr=vec2(uPointer.x,1.0-uPointer.y)*aspect;
float ptrLight=exp(-dot(p-ptr,p-ptr)*2.4);float t=uCalm>0.5?0.0:uPhase*0.18;
vec2 q=vec2(fbm(p*3.1+vec2(0.0,t*0.15)),fbm(p*3.1+vec2(5.2,1.3)));float warp=fbm(p*3.8+2.1*q);
float vein=smoothstep(0.62,0.77,warp)+0.45*smoothstep(0.47,0.51,abs(warp-0.52));float fiber=0.5+0.5*sin((p.x*26.0+q.x*9.0)+p.y*5.0);
vec3 deepOx=vec3(0.22,0.04,0.07);vec3 primeRose=vec3(0.50,0.11,0.16);vec3 tallow=vec3(0.92,0.81,0.72);
vec3 col=mix(deepOx,primeRose,0.35+0.65*fiber*(1.0-vein*0.5));col=mix(col,tallow,clamp(vein*0.42,0.0,0.48));
float wet=pow(clamp(ptrLight,0.0,1.0),1.6)*(0.14+0.12*vein);col+=vec3(1.0,0.88,0.82)*wet;
float vig=smoothstep(1.32,0.28,length((uv-0.5)*vec2(1.25,1.0)));col*=mix(0.66,1.02,vig);oCol=vec4(col,1.0);}`;
  function init(host) {
    cv = document.createElement('canvas'); cv.id = 'bacon'; Object.assign(cv.style, { position: 'absolute', inset: 0, width: '100%', height: '100%', zIndex: 0, pointerEvents: 'none', display: 'none' }); host.prepend(cv);
    gl = cv.getContext('webgl2'); if (!gl) return false;
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    host.addEventListener('pointermove', e => { const r = host.getBoundingClientRect(); ptr = [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height]; });
    return true;
  }
  function set(v) { on = v; if (cv) cv.style.display = v ? 'block' : 'none'; }
  function draw(calm) {
    if (!on || !gl) return; const r = cv.getBoundingClientRect(), d = Math.min(1.5, devicePixelRatio || 1), w = Math.round(r.width * d), h = Math.round(r.height * d);
    if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } gl.viewport(0, 0, w, h); gl.useProgram(prog);
    gl.uniform2f(gl.getUniformLocation(prog, 'uRes'), w, h); gl.uniform1f(gl.getUniformLocation(prog, 'uPhase'), (performance.now() - t0) / 1000);
    gl.uniform1f(gl.getUniformLocation(prog, 'uCalm'), calm ? 1 : 0); gl.uniform2f(gl.getUniformLocation(prog, 'uPointer'), ptr[0], ptr[1]); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  return { init, set, draw };
})();
