// Compare two distributions. Each side partitions exactly one unit of height.
const lens=$('#lens'), surface=$('#density')
let gpu
function initLens(){
 const gl=surface.getContext('webgl2')
 if(!gl)return null
 const program=gl.createProgram()
 for(const [kind,body] of [[gl.VERTEX_SHADER,`
 uniform vec4 span;
 void main(){
   float i=float(gl_VertexID);
   float x=fract(i*.618034);
   float y=fract(i*.41421356);
   vec2 bounds=mix(span.xy,span.zw,smoothstep(.08,.92,x));
   gl_Position=vec4(2.*x-1.,.96-1.92*mix(bounds.x,bounds.y,.02+.96*y),0.,1.);
   gl_PointSize=2.2;
 }`],[gl.FRAGMENT_SHADER,`
 precision highp float;
 uniform vec3 ink;out vec4 pixel;
 void main(){pixel=vec4(ink,.7*max(0.,1.-2.*length(gl_PointCoord-.5)));}
 `]]){
  const shader=gl.createShader(kind)
  gl.shaderSource(shader,'#version 300 es\n'+body);gl.compileShader(shader)
  if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(shader))
  gl.attachShader(program,shader)
 }
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
 gl.useProgram(program);gl.enable(gl.BLEND)
 gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
 const span=gl.getUniformLocation(program,'span'),ink=gl.getUniformLocation(program,'ink')
 return rows=>{
  gl.clear(gl.COLOR_BUFFER_BIT)
  let start=0,end=0,used=0
  rows.forEach(([name,a,b],i)=>{
   const css=getComputedStyle(document.body).getPropertyValue(['--a','--b','--c','--d'][i%4])
   gl.uniform3fv(ink,css.trim().slice(1).match(/../g).map(h=>parseInt(h,16)/255))
   gl.uniform4f(span,start,start+a,end,end+b)
   start+=a;end+=b
   const next=Math.round((start+end)*131072)
   gl.drawArrays(gl.POINTS,0,next-used);used=next
  })
  return used
 }
}
function compareShares(){
 if(!lens.open)return
 let titles,raw
 if(J){
  titles=['Patients','Return visits']
  raw=group(R.filter(r=>!s.back||r.returns),r=>r[s.group]).map(([name,g])=>[name,g.length,sum(g,r=>r.returns)])
 }else if(W){
  titles=['Countries / territories','Population']
  raw=group(R.filter(r=>r.series[s.year]),r=>r.region).map(([name,g])=>[name,g.length,sum(g,r=>r.series[s.year][2])])
 }else{
  titles=B?['Member months',F[s.measure].label]:['2024 events','2025 events']
  raw=group(R,r=>r[s.group]).map(([name,g])=>[name,...[2024,2025].map((year,i)=>sum(g.filter(r=>r.year===(B?s.year:year)),r=>r[B&&!i?'months':s.measure]))])
 }
 const left=sum(raw,r=>r[1]),right=sum(raw,r=>r[2])
 const rows=raw.map(([n,a,b])=>[n,a/left,b/right]).sort((a,b)=>b[1]-a[1])
 $('#shares').innerHTML='<table><thead><tr><th>Top to bottom</th>'+titles.map(t=>'<th>'+esc(t)+'</th>').join('')+'</tr></thead><tbody>'+
 rows.map(([n,a,b])=>'<tr><td>'+esc(n)+'</td><td>'+fmt(a*100,2)+'%</td><td>'+fmt(b*100,2)+'%</td></tr>').join('')+'</tbody></table>'
 if(gpu===undefined)gpu=initLens()
 surface.hidden=!gpu
 $('#units').textContent=(J?'Full 30-day follow-up':W?'Complete observations · '+s.year:B?s.year+' · '+F[s.measure].label:F[s.measure].label+' · counts before rate adjustment')+
 '. '+(gpu?fmt(gpu(rows))+' WebGL2 samples. Band height at each edge shows share. The texture represents no individual records.':'Shares shown in the table.')
}
lens.ontoggle=compareShares
