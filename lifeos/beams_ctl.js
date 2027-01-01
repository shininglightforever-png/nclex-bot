'use strict';
/* Same light-beam shader as LifeOS beams.js, but driven frame by frame for video rendering. */
(()=>{
const canvas=document.getElementById('beams');
const gl=canvas.getContext('webgl',{antialias:false,alpha:false,preserveDrawingBuffer:true});
const vertex='attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const fragment=`precision highp float;
uniform vec2 size,hand;uniform float time,pull;uniform vec3 taps[3],tint[7],glow,base;
void main(){
 vec2 uv=gl_FragCoord.xy/size;float wide=size.x/size.y;vec2 q=vec2(uv.x*wide,uv.y),h=vec2(hand.x*wide,hand.y);
 float shift=0.;
 for(int k=0;k<3;k++){float age=taps[k].z;if(age>=0.&&age<2.6){float d=distance(q,vec2(taps[k].x*wide,taps[k].y));shift+=sin((d-age*.95)*17.)*exp(-abs(d-age*.95)*5.)*exp(-age*1.5)*.085;}}
 vec3 light=base*.085+base*.22*(1.-uv.y)*.55;
 float reach=exp(-pow((q.y-h.y)*1.7,2.));
 for(int n=0;n<7;n++){
  float i=float(n),f=(i+.5)/7.;
  float x=f*wide*1.16-.08*wide+(uv.y-.5)*(.34+.10*sin(i*2.1))+sin(time*(.16+.035*i)+i*1.9+uv.y*1.5)*.075*wide;
  x+=(h.x-x)*pull*reach*.66*exp(-abs(h.x-x)/(wide*.42));
  x+=shift*(1.+.35*sin(i*3.));
  float d=q.x-x,side=mod(i,2.)<.5?1.:-1.;d*=side;
  float sheet=d>0.?exp(-d*(4.6+i*.3)/max(1.,wide*.42)):exp(d*40.);
  float core=exp(-abs(d)*95.)*.85+exp(-abs(d)*19.)*.34;
  float fade=.42+.58*smoothstep(0.,.9,mod(i,3.)<1.?uv.y:1.-uv.y);
  float shimmer=.78+.22*sin(time*.5+i*2.4+uv.y*3.);
  vec3 c=tint[n];light+=(c*sheet*.82+mix(c,vec3(1.),.45)*core)*fade*shimmer;
 }
 float near=distance(q,h);light+=glow*exp(-near*4.2)*pull*.95;
 light=1.-exp(-light*1.45);
 float grain=fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453);
 gl_FragColor=vec4(light+(grain-.5)*.016,1.);
}`;
const build=(type,code)=>{const s=gl.createShader(type);gl.shaderSource(s,code);gl.compileShader(s);return s};
const program=gl.createProgram();gl.attachShader(program,build(gl.VERTEX_SHADER,vertex));gl.attachShader(program,build(gl.FRAGMENT_SHADER,fragment));gl.linkProgram(program);gl.useProgram(program);
gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
const p=gl.getAttribLocation(program,'p');gl.enableVertexAttribArray(p);gl.vertexAttribPointer(p,2,gl.FLOAT,false,0,0);
const at=Object.fromEntries(['size','hand','time','pull','taps','tint','glow','base'].map(n=>[n,gl.getUniformLocation(program,n)]));
const c=window.LifeOSLight();gl.uniform3fv(at.tint,new Float32Array(c.tint));gl.uniform3fv(at.glow,new Float32Array(c.glow));gl.uniform3fv(at.base,new Float32Array(c.base));
window.BEAMS={
  size(w,h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h)},
  // t seconds; pull 0..1 (beams bend toward hand); taps [[x,y,age],...] ripples
  frame(t,hand,pull,taps){
    gl.uniform2f(at.size,canvas.width,canvas.height);gl.uniform2f(at.hand,hand[0],hand[1]);gl.uniform1f(at.time,t+20);gl.uniform1f(at.pull,pull);
    const tp=[0,1,2].flatMap(i=>taps[i]?taps[i]:[0,0,-1]);gl.uniform3fv(at.taps,new Float32Array(tp));gl.drawArrays(gl.TRIANGLES,0,3);
    return canvas.toDataURL('image/jpeg',0.92);
  }
};
})();
