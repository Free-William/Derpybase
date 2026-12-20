// One instance per assignment. A vertex is a texture sample, never a unit of work.
function loom(canvas,state){
 const gl=canvas.getContext('webgl2',{premultipliedAlpha:true})
 if(!gl)return 'Text routes'
 const program=gl.createProgram()
 function attach(type,src){
  const sh=gl.createShader(type)
  gl.shaderSource(sh,'#version 300 es\n'+src)
  gl.compileShader(sh)
  if(!gl.getShaderParameter(sh,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(sh))
  gl.attachShader(program,sh)
 }
 attach(gl.VERTEX_SHADER,`
 in vec2 ends;in vec3 ink;out vec3 color;uniform float clock;
 float hash(float n){return fract(sin(n*17.13)*4375.73);}
 void main(){
  float i=float(gl_VertexID), t=fract(i/32768.+clock);
  float wave=sin(3.14159*t);
  float offset=(hash(i)-.5)*(.03+.21*wave);
  float y=mix(ends.x,ends.y,smoothstep(0.,1.,t))+offset+
    .045*wave*sin(14.*t+6.*clock+float(gl_InstanceID));
  gl_Position=vec4(2.*t-1.,y,0.,1.);
  gl_PointSize=1.65;color=ink;
 }`)
 attach(gl.FRAGMENT_SHADER,`precision highp float;in vec3 color;out vec4 pixel;
 uniform float opacity;void main(){pixel=vec4(color,opacity);}`)
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program))
 gl.useProgram(program)
 const style=looks[+state.paper],data=[]
 for(const [,owner,stage] of state.work){
  const index=stages.indexOf(stage)
  data.push(1-(2*owner+1)/state.team.length,1-(2*index+1)/4,...style.inks[index].slice(1).match(/../g).map(x=>parseInt(x,16)/255))
 }
 gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
 gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW)
 for(const [key,size,offset] of [['ends',2,0],['ink',3,8]]){
  const a=gl.getAttribLocation(program,key)
  gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,size,gl.FLOAT,false,20,offset);gl.vertexAttribDivisor(a,1)
 }
 gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
 gl.uniform1f(gl.getUniformLocation(program,'opacity'),style.alpha)
 const time=gl.getUniformLocation(program,'clock'),motion=matchMedia('(prefers-reduced-motion: reduce)')
 let frame
 function paint(t=0){
  if(!canvas.isConnected)return
  gl.viewport(0,0,canvas.width,canvas.height);gl.clear(gl.COLOR_BUFFER_BIT)
  gl.uniform1f(time,t*.001*style.speed)
  gl.drawArraysInstanced(gl.POINTS,0,32768,state.work.length)
  if(!motion.matches && !state.paused)frame=requestAnimationFrame(paint)
 }
 paint()
 return ()=>{cancelAnimationFrame(frame);gl.getExtension('WEBGL_lose_context')?.loseContext()}
}
